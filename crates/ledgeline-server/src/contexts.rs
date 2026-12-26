//! Read-only projection of an already balanced, processed journal.
//! Detail, edits, import and duplicate detection always use the original snapshot.
use std::collections::{BTreeMap, BTreeSet};
use std::hash::{DefaultHasher, Hash, Hasher};
use std::sync::Arc;

use axum::http::{HeaderMap, HeaderValue};
use ledgeline_core::model::Journal;
use serde::Deserialize;

use crate::{AppState, Snapshot, error::AppError, generation_of, journal_api::ViewCache};

pub(crate) const HEADER: &str = "x-ledgeline-context";

pub(crate) fn identity(journal: &Journal) -> String {
    let mut hash = DefaultHasher::new();
    journal.source_files.first().hash(&mut hash);
    journal.source_name.hash(&mut hash);
    format!("{:016x}", hash.finish())
}

#[derive(Deserialize)]
struct Selection {
    journal: String,
    revision: String,
    selected: BTreeSet<String>,
    exceptions: BTreeMap<String, String>,
}

impl Selection {
    fn matches(&self, account: &str) -> bool {
        let owner = self
            .exceptions
            .get(account)
            .map(String::as_str)
            .or_else(|| account.split(':').nth(1));
        owner.is_some_and(|name| self.selected.contains(name))
    }

    fn project(&self, source: &Journal) -> Journal {
        let mut journal = source.clone();
        for transactions in [&mut journal.transactions, &mut journal.time_transactions] {
            transactions.retain_mut(|txn| {
                txn.postings.retain(|p| self.matches(&p.account.0));
                !txn.postings.is_empty()
            });
        }
        journal.periodic_transactions.retain_mut(|goal| {
            let mut elided = None;
            let mut kept = 0;
            let mut index = 0;
            goal.postings.retain(|p| {
                let keep = self.matches(&p.account.0);
                if keep {
                    if goal.elided == Some(index) {
                        elided = Some(kept);
                    }
                    kept += 1;
                }
                index += 1;
                keep
            });
            goal.elided = elided;
            kept > 0
        });
        // Keep ancestor type declarations even when only a legacy leaf belongs.
        let mut ancestors = BTreeSet::new();
        for name in journal
            .transactions
            .iter()
            .flat_map(|t| &t.postings)
            .map(|p| p.account.0.as_str())
            .chain(
                source
                    .accounts
                    .iter()
                    .map(|a| a.name.0.as_str())
                    .filter(|n| self.matches(n)),
            )
        {
            for (end, _) in name.match_indices(':') {
                ancestors.insert(&name[..end]);
            }
        }
        journal
            .accounts
            .retain(|a| self.matches(&a.name.0) || ancestors.contains(a.name.0.as_str()));
        journal
    }
}

// One derived view per generation. Concurrent tabs can evict each other's
// entry, but each request holds its own immutable Arc until it finishes.
pub(crate) type Cache = tokio::sync::Mutex<Option<(HeaderValue, Arc<Snapshot>)>>;

pub(crate) struct FullRows {
    pub journal: Arc<Journal>,
    pub view: Arc<ViewCache>,
    pub positions: Vec<usize>,
}

impl AppState {
    pub(crate) async fn read_view(&self, headers: &HeaderMap) -> Result<Arc<Snapshot>, AppError> {
        let source = self.snapshot();
        let Some(header) = headers.get(HEADER) else {
            return Ok(source);
        };
        let mut cache = source.context.lock().await;
        if let Some((key, view)) = &*cache {
            if key == header {
                return Ok(Arc::clone(view));
            }
        }
        let bad = || AppError::BadRequest("Invalid financial context. Refresh the journal.".into());
        let selection: Selection = serde_json::from_slice(header.as_bytes()).map_err(|_| bad())?;
        if selection.selected.is_empty()
            || selection.selected.contains("")
            || selection.journal != identity(&source.raw)
            || selection.revision.len() != 32
            || !selection.revision.bytes().all(|b| b.is_ascii_hexdigit())
        {
            return Err(bad());
        }
        let original = Arc::clone(&source);
        let view = tokio::task::spawn_blocking(move || {
            let journal = Arc::new(selection.project(&original.journal));
            let etag = HeaderValue::from_str(&format!(
                "\"{}-{}\"",
                generation_of(&original.etag),
                selection.revision
            ))
            .map_err(|_| bad())?;
            Ok::<_, AppError>(Arc::new(Snapshot {
                etag,
                full_rows: Some(FullRows {
                    journal: Arc::clone(&original.journal),
                    view: Arc::clone(&original.view),
                    positions: original
                        .journal
                        .transactions
                        .iter()
                        .enumerate()
                        .filter(|(_, txn)| {
                            txn.postings.iter().any(|p| selection.matches(&p.account.0))
                        })
                        .map(|(i, _)| i)
                        .collect(),
                }),
                view: ViewCache::warmed(&journal, original.storage(), Default::default()),
                journal,
                raw: Arc::clone(&original.raw),
                location: original.location.clone(),
                auto: original.auto.clone(),
                version: original.version.clone(),
                accountnames: original.accountnames.clone(),
                accounts: original.accounts.clone(),
                commodities: original.commodities.clone(),
                journal_info: original.journal_info.clone(),
                transactions: Default::default(),
                prices: Default::default(),
                projections: Default::default(),
                conf: Default::default(),
                context: Default::default(),
            }))
        })
        .await
        .map_err(|e| AppError::Internal(e.to_string()))??;
        *cache = Some((header.clone(), Arc::clone(&view)));
        Ok(view)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use axum::{
        Router,
        body::Body,
        http::{Request, StatusCode},
    };
    use http_body_util::BodyExt;
    use serde_json::{Value, json};
    use tower::ServiceExt;

    async fn get(app: &Router, route: &str, selection: Option<Value>) -> (StatusCode, Value) {
        let mut request = Request::builder().uri(route);
        if let Some(selection) = selection {
            request = request.header(HEADER, selection.to_string());
        }
        let response = app
            .clone()
            .oneshot(request.body(Body::empty()).unwrap())
            .await
            .unwrap();
        let status = response.status();
        let bytes = response.into_body().collect().await.unwrap().to_bytes();
        (
            status,
            serde_json::from_slice(&bytes).unwrap_or(Value::Null),
        )
    }

    #[tokio::test]
    async fn scoped_http_rows_keep_full_transactions_and_restore_the_consolidated_view() {
        let original = ledgeline_core::parse_journal(
            include_str!("../../../fixtures/contexts/small.journal"),
            "small.journal",
        )
        .unwrap();
        let app = crate::app(&original);
        let route = "/api/journal/rows?collapse=false";
        let (_, baseline) = get(&app, route, None).await;
        let mut selection = json!({"journal": identity(&original), "revision": "0123456789abcdef0123456789abcdef", "selected": ["PJ"], "exceptions": {}});
        let (status, rows) = get(&app, route, Some(selection.clone())).await;
        assert_eq!(status, StatusCode::OK);
        assert_eq!(rows["total"], 5);
        let purchase = rows["rows"]
            .as_array()
            .unwrap()
            .iter()
            .find(|row| row["index"] == 3)
            .unwrap();
        assert_eq!(purchase["postings"].as_array().unwrap().len(), 3);
        assert_eq!(
            get(
                &app,
                "/api/journal/rows?q=Conjunto",
                Some(selection.clone())
            )
            .await
            .1["total"],
            0
        );
        selection["exceptions"] = json!({"Assets:Antiga": "PJ"});
        assert_eq!(
            get(&app, route, Some(selection.clone())).await.1["total"],
            6
        );
        selection["selected"] = json!(["PJ2"]);
        assert_eq!(
            get(&app, route, Some(selection.clone())).await.1["total"],
            1
        );
        selection["selected"] = json!(["Missing"]);
        assert_eq!(
            get(&app, route, Some(selection.clone())).await.1["total"],
            0
        );
        assert_eq!(get(&app, route, None).await.1, baseline);
        assert_eq!(original.transactions.len(), 8);
    }

    #[tokio::test]
    async fn rejects_stale_books_empty_selection_and_malformed_revisions() {
        let original = ledgeline_core::parse_journal(
            include_str!("../../../fixtures/contexts/small.journal"),
            "small.journal",
        )
        .unwrap();
        let app = crate::app(&original);
        let valid = json!({"journal": identity(&original), "revision": "0123456789abcdef0123456789abcdef", "selected": ["PJ"], "exceptions": {}});
        for (field, value) in [
            ("journal", json!("another book")),
            ("revision", json!("invalid")),
            ("selected", json!([])),
            ("selected", json!([""])),
        ] {
            let mut invalid = valid.clone();
            invalid[field] = value;
            assert_eq!(
                get(&app, "/api/reports/balancesheet", Some(invalid))
                    .await
                    .0,
                StatusCode::BAD_REQUEST
            );
        }
    }

    #[test]
    fn projects_balanced_amounts_without_renumbering_or_mutating() {
        let original = ledgeline_core::parse_journal(
            include_str!("../../../fixtures/contexts/small.journal"),
            "small.journal",
        )
        .unwrap();
        let selection = Selection {
            journal: identity(&original),
            revision: String::new(),
            selected: BTreeSet::from(["PJ".into()]),
            exceptions: BTreeMap::from([("Assets:Antiga".into(), "PJ".into())]),
        };
        let view = selection.project(&original);
        assert_eq!(
            view.transactions
                .iter()
                .map(|t| t.index.0)
                .collect::<Vec<_>>(),
            [1, 2, 3, 4, 6, 7]
        );
        assert_eq!(view.transactions[1].postings.len(), 1);
        assert_eq!(view.transactions[2].postings.len(), 2);
        assert_eq!(original.transactions[2].postings.len(), 3);
        assert_eq!(original.transactions.len(), 8);
    }
}

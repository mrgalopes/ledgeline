# Contextos financeiros locais

## Uso

O botão **Todos**, no cabeçalho, permite marcar um ou vários contextos sem recarregar.
Em **Configurar contextos**, descubra nomes pelo segundo nível das contas, adicione,
renomeie ou remova contextos e atribua contas legadas por nome completo.
Nenhum nome pessoal é fixado no código da aplicação.

**Todos** mantém a visão original, incluindo contas sem contexto. A descoberta
automática sugere segundos níveis presentes em mais de uma classe; outros nomes
podem ser adicionados manualmente. `PJ` não seleciona `PJ2` nem `DespesasPJ`.
As exceções são exatas e têm precedência sobre a hierarquia.

As preferências são guardadas por journal no armazenamento existente do Ledgeline.
No modo de preferências no navegador, ficam no localStorage, com chave por journal.
Remover o último contexto mantém a configuração vazia, sem redescobri-la ao abrir.
Renomear preserva as contas existentes por exceções; contas futuras com o segmento
antigo precisam ser atribuídas explicitamente. Nenhuma conta é renomeada no journal.

Nas sugestões de contas, **Sugerir também contas externas** amplia o autocomplete.
Transações abertas e edição mantêm todas as partidas; o marcador **Externa** mostra
contrapartidas fora da seleção. As prévias, regras e detecção de duplicidades da
importação continuam usando os dados completos. Destinos cujos nomes contêm o
contexto recebem indicação de preferência; os demais destinos continuam disponíveis.
O destino não é inferido pelo conteúdo contábil dos arquivos.

## Arquitetura e extensão

Pontos de extensão encontrados: snapshot imutável do servidor, relatórios nativos,
cache de visualizações do journal, stores Svelte, autocomplete compartilhado e
preferências tipadas existentes. A implementação segue esses pontos, sem dependências
novas, mudanças no flake ou alterações no formato dos journals.

`crates/ledgeline-server/src/contexts.rs` centraliza a projeção de leitura. Primeiro
o motor processa e resolve a contabilidade completa; depois a projeção retém somente
as **partidas** selecionadas. Filtrar transações inteiras incluiria contrapartidas
externas e alteraria os totais. A projeção não é rebalanceada, nem gravada.
Valores continuam usando a precisão decimal do motor existente.

Relatórios, patrimônio, fluxos, posições, gráficos e indicadores recebem essa
projeção. A lista filtra pelas partidas selecionadas, mas serve a transação completa,
mantendo índices de edição e fingerprints. Escrita e deduplicação usam o snapshot
original. Um cache por snapshot evita recalcular a projeção a cada requisição;
requisições concorrentes mantêm referências imutáveis próprias.

`web/src/lib/contexts/` concentra seleção, configuração e cabeçalhos HTTP. Os stores
invalidam resultados ao trocar de seleção e descartam respostas de outro contexto.
As três preferências são privadas por journal e não podem ser fixadas ao lado dos
arquivos contábeis. `ui_prefs_endpoints.rs` verifica essa persistência.

Arquivos alterados: módulo de contextos e APIs de journal/relatórios/revisão no
servidor; schemas de preferências no core e web; cliente HTTP, stores de recursos e
journal; cabeçalho, visualizações de partidas, revisão e destino da importação;
testes correspondentes; fixtures e esta documentação. `agente-isolado` já estava
presente ao retomar o trabalho e não foi usado nem modificado.

## Fixtures e execução isolada

`fixtures/contexts/small.journal` tem oito transações verificáveis à mão. Para PJ:
banco = 60 BRL; fundos = 2 FII; dólares = 2 USD; resultado = 100 BRL + 2 USD.
Patrimônio valorizado = 80 BRL em janeiro e 94 BRL em fevereiro. Atribuir
`Assets:Antiga` a PJ acrescenta 3 BRL. A transação Compras tem três partidas, das
quais somente duas pertencem a PJ.

`generate.py` usa seed 20260110 e gera 4.380 transações, 177 contas, três arquivos
anuais incluídos pelo principal, aliases, acentos, BRL/USD/EUR, investimentos,
cotações, cartões, transferências e extratos CSV/OFX/XLSX determinísticos.

Na raiz do repositório, com as dependências locais já disponíveis:

```sh
python3 fixtures/contexts/isolated.py python3 fixtures/contexts/generate.py target/contexts-demo
python3 fixtures/contexts/isolated.py cargo build --offline -p ledgeline --no-default-features --features external-tools
python3 fixtures/contexts/isolated.py target/debug/ledgeline --server target/contexts-demo/main.journal --port 0
```

O gerador exige destino inexistente. `target/contexts-demo` já foi gerado nesta
retomada; nesse caso, comece pelo comando de build. Abra a URL impressa pelo servidor
em uma **janela privativa nova**, usando exclusivamente o journal sintético.
Feche essa janela ao terminar. O binário oferece a interface gráfica no navegador;
as operações mensais e configurações de contexto não exigem terminal.

O wrapper limpa o ambiente herdado e isola HOME, todos os XDG, LEDGER_FILE,
configuração, dados e recentes do Ledgeline. Não fornece credenciais, nem lê perfis
pessoais. Usa ferramentas do sistema/Nix e cache Cargo dentro de `target`; não
baixa dependências. Não é um sandbox de sistema de arquivos: use-o somente com os
comandos e fixtures sintéticos documentados. Os comparadores criam e encerram seu
próprio servidor em porta aleatória, sem consultar aplicações já em execução.

Para reconstruir a interface antes do binário:

```sh
cd web
python3 ../fixtures/contexts/isolated.py node ../node_modules/vite/bin/vite.js build
```

Comparadores contábeis, a partir da raiz:

```sh
python3 -u fixtures/contexts/verify.py target/debug/ledgeline
python3 -u fixtures/contexts/verify_large.py target/debug/ledgeline
```

Ambos chamam hledger 2 com `--no-conf` e journal sintético explícito. Comparam
balanço e resultado; o pequeno também compara saldos individuais, registros,
patrimônio valorizado e valores manuais. Verificam restauração do consolidado e
integridade dos arquivos. O grande verifica determinismo, prévias de importação
e tempos de resposta.

## Evidências desta retomada

- Baseline web, cópia sem alterações: **4.952 aprovados**, 87 ignorados.
- Suíte web com a implementação inicial: **4.955 aprovados**, 87 ignorados.
- Testes finais de contextos: **5 aprovados**, incluindo persistência no navegador
  e nas preferências do motor, renomeação, remoção e exceções acentuadas.
- Rust: **3 testes de contextos** e **36 de preferências** aprovados.
- Integração: **81 relatórios**, **21 posições**, **27 revisão** e **102 importação**
  aprovados. Importação repetida com o opt-in de hledger 2 ativo, incluindo
  deduplicação e preservação das regras: 102 aprovados, seis ignorados.
- `svelte-check`: zero erros e avisos; TypeScript sem erros; build headless aprovado.
- Comparador pequeno: quatro seleções, exceção legada e valores manuais aprovados.
- Comparador grande: seis seleções e três formatos de extrato aprovados.
- Medianas de balanço, cinco consultas: Todos 11,50 ms; Gabriel 3,82 ms;
  Conjunto 4,97 ms; PJ 4,98 ms; Terceiros 4,39 ms; PJ+Conjunto 5,40 ms.
  São medições locais em debug, sem comparação de desempenho com um binário upstream.

Logs locais ficam em `target/contexts-*.log`. A baseline web foi recuperada e
executada ao retomar uma implementação já modificada; não há evidência recuperada
de baseline Rust anterior às alterações.

Capturas sintéticas produzidas na etapa anterior e inspecionadas nesta retomada:
[seletor e journal](context.png), [indicadores filtrados](report.png).
Não são novas capturas da última alteração do formulário de configuração.

## Limitações de validação

- Não foi executada a suíte Rust inteira. A tentativa de testes unitários do core
  parou porque `alloca 0.4.0` não está no cache offline; não foi feito download.
- Não foi reexecutada a suíte E2E completa em navegador nem a GUI desktop. Os
  testes de interface executados usam jsdom e não validam geometria ou renderização.
- Os 87 testes web e seis testes de integração ignorados continuam sem validação.
- Projeções hipotéticas, sugestões de correspondências e diagnósticos globais
  mantêm seu escopo original; não são novos relatórios contábeis filtrados.
- A escolha de journal de destino recebe apenas uma indicação pelo nome do
  arquivo. Não há mapeamento automático de contexto para arquivo financeiro.

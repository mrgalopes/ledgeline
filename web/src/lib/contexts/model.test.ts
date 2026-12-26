import {describe, expect, it} from "vitest";
import {configure, discover, includesAccount, rename, restore} from "./model";

describe("financial contexts", () => {
    const accounts = ["Assets:PJ:Banco", "Income:PJ:Receita", "Assets:Casa:Banco", "Assets:Antiga"];
    it("suggests recurring segments and leaves unconfigured books consolidated", () => {
        expect(discover(accounts)).toEqual(["PJ"]);
        expect(restore(null, ["Assets:Bank"])).toEqual({names: [], selected: [], exceptions: {}});
        expect(accounts.every((a) => includesAccount(restore(null, accounts), a))).toBe(true);
    });
    it("matches whole second segments and exact overrides", () => {
        const prefs = {names: ["PJ", "Casa"], selected: ["PJ"], exceptions: {"Assets:Antiga": "PJ", "Assets:PJ:Banco": "Casa"}};
        expect(accounts.filter((a) => includesAccount(prefs, a))).toEqual(["Income:PJ:Receita", "Assets:Antiga"]);
        for (const a of ["Assets:PJ2", "Assets:DespesasPJ", "Assets:Antiga:Sub", "PJ", "Assets:Casa:PJ"]) expect(includesAccount(prefs, a)).toBe(false);
        expect(accounts.filter((a) => includesAccount({...prefs, selected: prefs.names}, a))).toEqual(accounts);
        expect(configure(prefs, ["Casa", " Casa ", "A:B"])).toEqual({names: ["Casa"], selected: [], exceptions: {"Assets:PJ:Banco": "Casa"}});
    });
    it("updates selection and legacy assignments on rename and removal", () => {
        const prefs = {names: ["PJ"], selected: ["PJ"], exceptions: {"Assets:Antiga": "PJ"}};
        const changed = rename(prefs, "PJ", "Empresa");
        expect(changed).toEqual({names: ["Empresa"], selected: ["Empresa"], exceptions: {"Assets:Antiga": "Empresa"}});
        expect(includesAccount(changed, "Assets:Antiga")).toBe(true);
        expect(configure(changed, [])).toEqual({names: [], selected: [], exceptions: {}});
        expect(rename(prefs, "PJ", "A:B")).toBe(prefs);
        expect(rename(prefs, "PJ", "Empresa", ["Assets:PJ:Banco", "Assets:PJ2:Banco"]).exceptions).toEqual({
            "Assets:Antiga": "Empresa",
            "Assets:PJ:Banco": "Empresa",
        });
        expect(restore(JSON.stringify(changed), [])).toEqual(changed);
    });
});

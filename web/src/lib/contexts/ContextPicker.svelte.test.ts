import {fireEvent, render, screen} from "@testing-library/svelte";
import {expect, it, vi} from "vitest";
import ContextPicker from "./ContextPicker.svelte";
import {contexts} from "./store.svelte";

it("restores the selection per book and only widens autocomplete on request", async () => {
    const accounts = ["Assets:PJ:Conta", "Income:PJ:Receita", "Assets:Casa:Conta", "Expenses:Casa:Aluguel"];
    contexts.open("first", accounts);
    render(ContextPicker, {props: {accounts}});
    await fireEvent.click(screen.getByText("Todos", {selector: "span"}));
    await fireEvent.click(screen.getByLabelText("PJ"));
    expect(contexts.matches("Assets:Casa:Conta")).toBe(false);
    await fireEvent.click(screen.getByLabelText("Sugerir também contas externas"));
    expect(contexts.external).toBe(true);
    expect(contexts.matches("Assets:Casa:Conta")).toBe(false);
    await fireEvent.click(screen.getByLabelText("Casa"));
    expect(contexts.prefs.selected).toEqual(["PJ", "Casa"]);
    contexts.open("second", accounts);
    expect(contexts.prefs.selected).toEqual([]);
    contexts.open("first", accounts);
    expect(contexts.prefs.selected).toEqual(["PJ", "Casa"]);
    expect(contexts.external).toBe(false);
    expect(contexts.headers("/api/import/preview")).toEqual({});
    expect(contexts.headers("/api/reports/accounts")).toHaveProperty("x-ledgeline-context");
    await fireEvent.click(screen.getByRole("button", {name: "Todos"}));
    expect(contexts.headers("/api/reports/accounts")).toEqual({});
});

it("persists through journal-scoped engine preferences including accented legacy accounts", () => {
    const stored = {financialContexts: ["PJ", "Casa"], selectedContexts: ["PJ"], contextExceptions: ["Assets:Poupança antiga", "PJ"]};
    const save = vi.fn();
    contexts.open("engine-book", [], stored, save);
    expect(contexts.matches("Assets:Poupança antiga")).toBe(true);
    contexts.save({...contexts.prefs, selected: ["Casa"]});
    expect(save).toHaveBeenCalledWith({...stored, selectedContexts: ["Casa"]});
    const header = contexts.headers("/api/reports/accounts")["x-ledgeline-context"];
    expect(header).toMatch(/^[\x20-\x7e]+$/);
    expect(JSON.parse(header).exceptions).toEqual({"Assets:Poupança antiga": "PJ"});
    contexts.open("another-engine-book", [], {financialContexts: [""], selectedContexts: [], contextExceptions: []}, save);
    expect(contexts.prefs).toEqual({names: [], selected: [], exceptions: {}});
    contexts.open("engine-book", [], {...stored, selectedContexts: ["Casa"]}, save);
    expect(contexts.prefs.selected).toEqual(["Casa"]);
});

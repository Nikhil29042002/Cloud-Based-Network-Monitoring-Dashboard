import { test, expect, afterEach, vi } from "vitest";
import { render, screen, fireEvent, cleanup } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { Table, Editor, Alerts } from "./tables";
import { Login } from "./App";
import { Range, Health } from "./charts";
afterEach(cleanup);
test("empty results", () => {
  render(<Table data={[]} keys={[]} />);
  screen.getByText("No matching records");
});
test("device links", () => {
  render(
    <MemoryRouter>
      <Table keys={["name"]} data={[{ name: "Pune", ip: "10.1.1.1", id: 4 }]} />
    </MemoryRouter>,
  );
  expect(screen.getByRole("link").getAttribute("href")).toBe("/devices/4");
});
test("sort column", () => {
  const sort = vi.fn();
  render(<Table keys={["cpu"]} data={[{ cpu: 40 }]} sort={sort} />);
  fireEvent.click(screen.getByRole("button"));
  expect(sort).toHaveBeenCalledWith("cpu");
});
test("range selection", () => {
  const set = vi.fn();
  render(<Range value="60" set={set} />);
  fireEvent.change(screen.getByRole("combobox"), { target: { value: "1440" } });
  expect(set).toHaveBeenCalledWith("1440");
});
test("password visibility", () => {
  render(<Login />);
  fireEvent.click(screen.getByLabelText("Toggle password"));
  expect(screen.getByLabelText("Password").getAttribute("type")).toBe("text");
});
test("login validation", async () => {
  render(<Login />);
  fireEvent.click(screen.getByText("Sign in"));
  await screen.findByRole("alert");
});
test("viewer cannot acknowledge", () => {
  render(<Alerts data={[{ id: 2 }]} />);
  expect(screen.queryByText("Acknowledge")).toBeNull();
});
test("admin can resolve", () => {
  render(<Alerts data={[{ id: 2, acknowledged: new Date() }]} admin />);
  screen.getByText("Resolve");
  expect(screen.queryByText("Acknowledge")).toBeNull();
});
test("resolved alert details", () => {
  render(<Alerts data={[{ id: 2, resolved: new Date() }]} admin />);
  expect(screen.queryByText("Resolve")).toBeNull();
  fireEvent.click(screen.getByText("Details"));
  screen.getByText("Incident #2");
});
test("editing disabled rule", () => {
  render(<Editor rule row={{ enabled: false }} close={vi.fn()} />);
  expect((screen.getByRole("checkbox") as HTMLInputElement).checked).toBe(
    false,
  );
});
test("cancel device form", () => {
  const close = vi.fn();
  render(<Editor rule={false} row={{ ip: "10.0.1.8" }} close={close} />);
  screen.getByDisplayValue("10.0.1.8");
  fireEvent.click(screen.getByText("Cancel"));
  expect(close).toHaveBeenCalledOnce();
});
test("missing status counts default to zero", () => {
  render(
    <Health data={{ total: 7, statuses: [{ status: "Online", total: 7 }] }} />,
  );
  expect(screen.getAllByText("0")).toHaveLength(3);
});

import { render, screen, fireEvent } from "@testing-library/react";
import { expect, test } from "vitest";
import ClaimForm from "./ClaimForm.jsx";

test("shows an accessible error above the policy limit", () => {
  render(<ClaimForm />);
  fireEvent.change(screen.getByLabelText("Amount (INR)"), { target: { value: "90000" } });
  expect(screen.getByRole("alert").textContent).toContain("policy limit");
});

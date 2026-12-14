import { useState } from "react";

// Small form with validation + accessible error message (Day 2 topics)
export default function ClaimForm() {
  const [amount, setAmount] = useState("");
  const tooHigh = Number(amount) > 50000;
  return (
    <form aria-label="claim form">
      <label htmlFor="amt">Amount (INR)</label>
      <input id="amt" value={amount} onChange={(e) => setAmount(e.target.value)}
        aria-describedby={tooHigh ? "amt-err" : undefined} />
      {tooHigh && <p id="amt-err" role="alert">Amount is above the policy limit</p>}
    </form>
  );
}

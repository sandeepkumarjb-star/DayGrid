import datetime


class StepBasedTradeTracker:
    """Manages virtual trades and executes Method A Step-Based Trailing Stop-Loss.

    Rules:
    - At Entry: SL = Initial SL (1-Min High/Low)
    - At +1.0R: SL moves to Breakeven (Entry Price) -> Risk-Free
    - At +2.0R: SL moves to +1.0R Profit
    - At +3.0R+: SL trails 1.0R behind peak step
    """

    def __init__(
        self,
        symbol: str,
        trade_type: str,
        entry_price: float,
        initial_sl: float,
        entry_time: str,
    ):
        self.symbol = symbol
        self.trade_type = trade_type.upper()  # "BUY" or "SELL"
        self.entry_price = float(entry_price)
        self.initial_sl = float(initial_sl)
        self.active_sl = float(initial_sl)
        self.entry_time = entry_time

        # Calculate 1R Risk Value
        self.risk = abs(self.entry_price - self.initial_sl)

        # Tracking state
        self.peak_r = 0.0
        self.is_active = True
        self.exit_price = 0.0
        self.exit_time = ""
        self.exit_reason = ""
        self.current_step = 0  # 0: Initial, 1: Breakeven, 2: +1R locked, etc.

    def update(self, current_price: float, current_time: str):
        """Processes live Fyers LTP updates and applies Method A trailing rules."""
        if not self.is_active or self.risk == 0:
            return

        current_price = float(current_price)

        if self.trade_type == "BUY":
            gain_pts = current_price - self.entry_price
            current_r = gain_pts / self.risk
            self.peak_r = max(self.peak_r, current_r)

            # --- Method A Step Transitions ---
            if self.peak_r >= 1.0 and self.current_step < 1:
                self.active_sl = self.entry_price
                self.current_step = 1
                print(
                    f"🔒 [{self.symbol}] Step 1 (+1R): SL moved to Breakeven (₹{self.active_sl:.2f})"
                )

            elif self.peak_r >= 2.0 and self.current_step < 2:
                self.active_sl = self.entry_price + self.risk
                self.current_step = 2
                print(
                    f"🔒 [{self.symbol}] Step 2 (+2R): SL moved to +1R Profit (₹{self.active_sl:.2f})"
                )

            elif self.peak_r >= 3.0:
                target_step = int(self.peak_r)
                if target_step > self.current_step:
                    self.current_step = target_step
                    self.active_sl = self.entry_price + (
                        (self.current_step - 1) * self.risk
                    )
                    print(
                        f"🔒 [{self.symbol}] Step {self.current_step} (+{self.current_step}R): SL moved to ₹{self.active_sl:.2f}"
                    )

            if current_price <= self.active_sl:
                reason = "BREAKEVEN_EXIT" if self.current_step == 1 else "TRAILING_SL_HIT"
                if self.current_step == 0:
                    reason = "INITIAL_SL_HIT"
                self._close_trade(current_price, current_time, reason)

        elif self.trade_type == "SELL":
            gain_pts = self.entry_price - current_price
            current_r = gain_pts / self.risk
            self.peak_r = max(self.peak_r, current_r)

            if self.peak_r >= 1.0 and self.current_step < 1:
                self.active_sl = self.entry_price
                self.current_step = 1
                print(
                    f"🔒 [{self.symbol}] Step 1 (+1R): SL moved to Breakeven (₹{self.active_sl:.2f})"
                )

            elif self.peak_r >= 2.0 and self.current_step < 2:
                self.active_sl = self.entry_price - self.risk
                self.current_step = 2
                print(
                    f"🔒 [{self.symbol}] Step 2 (+2R): SL moved to +1R Profit (₹{self.active_sl:.2f})"
                )

            elif self.peak_r >= 3.0:
                target_step = int(self.peak_r)
                if target_step > self.current_step:
                    self.current_step = target_step
                    self.active_sl = self.entry_price - (
                        (self.current_step - 1) * self.risk
                    )
                    print(
                        f"🔒 [{self.symbol}] Step {self.current_step} (+{self.current_step}R): SL moved to ₹{self.active_sl:.2f}"
                    )

            if current_price >= self.active_sl:
                reason = "BREAKEVEN_EXIT" if self.current_step == 1 else "TRAILING_SL_HIT"
                if self.current_step == 0:
                    reason = "INITIAL_SL_HIT"
                self._close_trade(current_price, current_time, reason)

    def _close_trade(self, exit_price: float, exit_time: str, reason: str):
        self.is_active = False
        self.exit_price = exit_price
        self.exit_time = exit_time
        self.exit_reason = reason
        pnl_pts = (
            (self.exit_price - self.entry_price)
            if self.trade_type == "BUY"
            else (self.entry_price - self.exit_price)
        )
        final_r = pnl_pts / self.risk if self.risk > 0 else 0

        print(
            f"\n🏁 [TRADE CLOSED] {self.symbol} ({self.trade_type})"
            f"\n   Entry: ₹{self.entry_price:.2f} | Exit: ₹{exit_price:.2f} | P&L: {pnl_pts:+.2f} pts ({final_r:+.2f}R)"
            f"\n   Peak: {self.peak_r:.2f}R | Exit Reason: {reason}\n"
        )
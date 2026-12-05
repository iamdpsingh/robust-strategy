"""Independent rational-arithmetic signal/P&L oracle; never calls the strategy builder."""

from fractions import Fraction


def verify_trace(prices, fast, slow, threshold, mode, cost_bps, signals, net_returns):
    exact = [Fraction(str(p)) for p in prices]
    threshold = Fraction(str(threshold))
    cost = Fraction(str(cost_bps)) / 10000
    expected = []
    previous = 0
    for t in range(1, len(exact)):
        end = t
        if end < slow:
            signal = 0
        else:
            a = sum(exact[end - fast : end], Fraction(0)) / fast
            b = sum(exact[end - slow : end], Fraction(0)) / slow
            signal = (
                int(a > b * (1 + threshold)) if mode == "trend" else int(a < b * (1 - threshold))
            )
        expected.append(signal)
        value = signal * (exact[t] / exact[t - 1] - 1) - abs(signal - previous) * cost
        if signal != signals[t - 1] or abs(float(value) - float(net_returns[t - 1])) > 1e-12:
            raise ValueError("Independent signal/timing/cost oracle disagrees")
        previous = signal
    return {
        "verified": True,
        "method": "independent Fraction slicing and cost accounting",
        "periods": len(expected),
        "absolute_tolerance": "0.000000000001",
    }

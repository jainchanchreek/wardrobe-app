from statistics import median


class MetricsStore:
    def __init__(self) -> None:
        self.upload_success = 0
        self.render_success = 0
        self.render_fail = 0
        self.daily_active_users: set[int] = set()
        self.render_latencies: list[float] = []

    def track_upload(self) -> None:
        self.upload_success += 1

    def track_render_success(self, latency_seconds: float) -> None:
        self.render_success += 1
        self.render_latencies.append(latency_seconds)

    def track_render_fail(self) -> None:
        self.render_fail += 1

    def track_dau(self, user_id: int) -> None:
        self.daily_active_users.add(user_id)

    def p50(self) -> float | None:
        if not self.render_latencies:
            return None
        return float(median(self.render_latencies))

    def p95(self) -> float | None:
        if not self.render_latencies:
            return None
        sorted_values = sorted(self.render_latencies)
        idx = int(0.95 * (len(sorted_values) - 1))
        return float(sorted_values[idx])


metrics_store = MetricsStore()

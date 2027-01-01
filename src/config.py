import json
import multiprocessing as mp


class Config:
    def __init__(self, path="data/config.json"):
        with open(path, "r", encoding="utf-8") as f:
            self.data = json.load(f)

        self.days = self.data["days"]
        self.doctors = self.data["doctors"]
        self.mode = self.data.get("mode", "UNLIMITED")  # UNLIMITED, LIMIT, TIMEOUT
        self.limit = self.data.get("limit", 1)
        self.timeout = self.data.get("timeout", 10)
        self.workers = self.data.get("workers", mp.cpu_count())

        # Pravidla počtu lékařů na směně
        self.need_day_weekday = self.data.get("need_day_weekday", 1)
        self.need_day_weekend = self.data.get("need_day_weekend", self.need_day_weekday)
        self.need_night = self.data.get("need_night", 1)

        # Kvalifikace a individuální pravidla
        self.qualifications = self.data.get("qualifications", {})
        self.required_qual = self.data.get("required_qual", [])
        self.unavailable = self.data.get("unavailable", {})
        self.day_only = set(self.data.get("day_only", []))
        self.night_only = set(self.data.get("night_only", []))
        self.no_day_after_night = self.data.get("no_day_after_night", False)
        self.no_consecutive_nights = set(self.data.get("no_consecutive_nights", []))

        # Limity a vztahy
        self.min_shifts = self.data.get("min_shifts", {})
        self.max_shifts = self.data.get("max_shifts", {})
        self.max_consecutive_days = self.data.get("max_consecutive_days", {})
        self.forbidden_pairs = [set(p) for p in self.data.get("forbidden_pairs", [])]
        self.must_work_with = self.data.get("must_work_with", {})

    def required_count(self, day, shift):
        """Vrácí, kolik lékařů je potřeba na daný den a směnu (0=den, 1=noc)."""
        if shift == 1:
            return self.need_night
        is_weekend = (day % 7) in (5, 6)
        return self.need_day_weekend if is_weekend else self.need_day_weekday
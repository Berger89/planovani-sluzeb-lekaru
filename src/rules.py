from config import Config


class RuleChecker:
    def __init__(self, cfg: Config):
        self.cfg = cfg

    def can_assign(self, schedule, team, day, shift, doc):
        if shift == 1 and doc in schedule.get((day, 0), []):
            return False
        #  (0 = první den)
        if day in self.cfg.unavailable.get(doc, []):
            return False
        if doc in self.cfg.day_only and shift == 1:
            return False
        if doc in self.cfg.night_only and shift == 0:
            return False
        if self.cfg.no_day_after_night and shift == 0 and day > 0:
            if doc in schedule.get((day - 1, 1), []):
                return False
        if doc in self.cfg.no_consecutive_nights and shift == 1 and day > 0:
            if doc in schedule.get((day - 1, 1), []):
                return False
        for other in team:
            if {doc, other} in self.cfg.forbidden_pairs:
                return False
        if doc in self.cfg.max_shifts:
            count = sum(1 for docs in schedule.values() if doc in docs)
            if count >= self.cfg.max_shifts[doc]:
                return False
        # Max počet po sobě jdoucích dnů
        if doc in self.cfg.max_consecutive_days:
            max_c = self.cfg.max_consecutive_days[doc]
            streak = 0
            for d in range(day - 1, -1, -1):
                if doc in schedule.get((d, 0), []) or doc in schedule.get((d, 1), []):
                    streak += 1
                else:
                    break
            if streak >= max_c:
                return False
        return True

    def is_team_valid(self, team):
        for req in self.cfg.required_qual:
            if not any(req in self.cfg.qualifications.get(d, []) for d in team):
                return False
        for d in team:
            if d in self.cfg.must_work_with:
                allowed = self.cfg.must_work_with[d]
                if not any(other in allowed for other in team if other != d):
                    return False
        return True

    def is_schedule_complete_valid(self, schedule):
        for doc, min_s in self.cfg.min_shifts.items():
            count = sum(1 for docs in schedule.values() if doc in docs)
            if count < min_s:
                return False
        return True
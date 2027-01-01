import os
import time
import logging
from rules import RuleChecker


def worker_process(task_queue, cfg, pause_ev, stop_ev, sol_queue, stats, worker_id):
    """Samostatný proces: bere startovní kombinace z fronty a prohledává je."""
    checker = RuleChecker(cfg)
    logging.info(f"Worker {worker_id} spuštěn (PID: {os.getpid()})")

    while not stop_ev.is_set():
        try:
            start_team = task_queue.get(timeout=0.2)
        except Exception:
            break  # Fronta je prázdná, všechna práce rozdělena

        schedule = {(0, 0): list(start_team)}

        def backtrack(slot_idx):
            if stop_ev.is_set():
                return
            while not pause_ev.is_set():
                if stop_ev.is_set():
                    return
                time.sleep(0.1)

            if slot_idx == cfg.days * 2:
                if checker.is_schedule_complete_valid(schedule):
                    sol_queue.put(dict(schedule))
                    with stats.get_lock():
                        stats.value += 1
                return

            day, shift = divmod(slot_idx, 2)
            need = cfg.required_count(day, shift)
            team = []

            def pick(doc_idx):
                if stop_ev.is_set():
                    return
                if len(team) == need:
                    if checker.is_team_valid(team):
                        schedule[(day, shift)] = list(team)
                        backtrack(slot_idx + 1)
                        del schedule[(day, shift)]
                    return
                for i in range(doc_idx, len(cfg.doctors)):
                    d = cfg.doctors[i]
                    if checker.can_assign(schedule, team, day, shift, d):
                        team.append(d)
                        pick(i + 1)
                        team.pop()

            pick(0)

        backtrack(1)

    logging.info(f"Worker {worker_id} ukončen")
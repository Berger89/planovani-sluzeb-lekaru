import time
import logging
import threading
import multiprocessing as mp
from itertools import combinations

from config import Config
from rules import RuleChecker
from worker import worker_process
from exporter import HtmlExporter


class SchedulerApp:
    """Řídí paralelní procesy, synchronizační primitiva a konzolové ovládání."""
    def __init__(self, cfg: Config):
        self.cfg = cfg
        self.pause_ev = mp.Event()
        self.pause_ev.set()  # Zelená = běží
        self.stop_ev = mp.Event()
        self.sol_queue = mp.Queue()
        self.task_queue = mp.Queue()
        self.found_count = mp.Value("i", 0)
        self.processes = []
        self.solutions = []
        self.running = False

    def _monitor(self):
        start_time = time.time()
        while self.running or not self.sol_queue.empty():
            while not self.sol_queue.empty():
                self.solutions.append(self.sol_queue.get())
                if self.cfg.mode == "LIMIT" and len(self.solutions) >= self.cfg.limit:
                    logging.info(f"Dosažen limit {self.cfg.limit} řešení, zastavuji procesy.")
                    self.stop_ev.set()
            if self.cfg.mode == "TIMEOUT" and (time.time() - start_time) >= self.cfg.timeout:
                logging.info(f"Vypršel časový limit {self.cfg.timeout} s, zastavuji procesy.")
                self.stop_ev.set()
            if all(not p.is_alive() for p in self.processes) and self.sol_queue.empty():
                break
            time.sleep(0.05)

    def start(self):
        if self.running and any(p.is_alive() for p in self.processes):
            print("Výpočet už běží!")
            return
        self.solutions.clear()
        self.stop_ev.clear()
        self.pause_ev.set()
        with self.found_count.get_lock():
            self.found_count.value = 0

        while not self.task_queue.empty():
            self.task_queue.get()

        checker = RuleChecker(self.cfg)
        need0 = self.cfg.required_count(0, 0)
        valid_starts = 0
        for combo in combinations(self.cfg.doctors, need0):
            if checker.is_team_valid(combo) and all(
                checker.can_assign({}, combo[:i], 0, 0, combo[i]) for i in range(len(combo))
            ):
                self.task_queue.put(combo)
                valid_starts += 1

        self.processes = [
            mp.Process(
                target=worker_process,
                args=(self.task_queue, self.cfg, self.pause_ev, self.stop_ev, self.sol_queue, self.found_count, i),
            )
            for i in range(self.cfg.workers)
        ]
        self.running = True
        for p in self.processes:
            p.start()
        threading.Thread(target=self._monitor, daemon=True).start()
        msg = f"Spuštěno {len(self.processes)} procesů pro {valid_starts} počátečních větví (režim: {self.cfg.mode})."
        logging.info(msg)
        print(msg)

    def run_cli(self):
        print("=== PLÁNOVAČ SLUŽEB LÉKAŘŮ (OOP) ===")
        print("Příkazy: start | status | pause | resume | restart | export | stop")
        logging.info("Aplikace spuštěna, čeká na příkazy.")
        try:
            while True:
                cmd = input("\n> ").strip().lower()
                if cmd == "start":
                    self.start()
                elif cmd == "status":
                    alive = sum(1 for p in self.processes if p.is_alive())
                    state = "PAUZA" if not self.pause_ev.is_set() else ("BĚŽÍ" if alive else "HOTOVO")
                    msg = f"Aktivní procesy: {alive}/{len(self.processes)} | Nalezeno řešení: {len(self.solutions)} | Stav: {state}"
                    logging.info(f"STATUS -> {msg}")
                    print(msg)
                elif cmd == "pause":
                    self.pause_ev.clear()
                    logging.info("Výpočet pozastaven.")
                    print("Výpočet pozastaven.")
                elif cmd == "resume":
                    self.pause_ev.set()
                    logging.info("Výpočet obnoven.")
                    print("Výpočet obnoven.")
                elif cmd == "restart":
                    self.stop_ev.set()
                    for p in self.processes:
                        p.join(timeout=1)
                    self.running = False
                    logging.info("Výpočet restartován.")
                    self.start()
                    print("Výpočet restartován.")
                elif cmd == "export":
                    try:
                        HtmlExporter.export(self.solutions, self.cfg.days)
                        logging.info(f"Exportováno {len(self.solutions)} řešení do rozpis_pro_lekare.html")
                        print("Exportováno do rozpis_pro_lekare.html")
                    except OSError as e:
                        msg = f"Chyba při ukládání HTML souboru: {e}"
                        logging.error(msg)
                        print(msg)
                elif cmd == "stop":
                    self.stop_ev.set()
                    for p in self.processes:
                        p.terminate()
                    logging.info(f"Program ukončen příkazem stop. Nalezeno řešení: {len(self.solutions)}")
                    print("Všechny procesy ukončeny.")
                    break
                else:
                    logging.warning(f"Neznámý příkaz: {cmd}")
                    print("Neznámý příkaz.")
        except (KeyboardInterrupt, EOFError):
            self.stop_ev.set()
            for p in self.processes:
                p.terminate()
            logging.info("Program ukončen uživatelem (Ctrl+C / EOF).")
            print("\nProgram ukončen uživatelem.")
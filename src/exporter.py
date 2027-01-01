class HtmlExporter:
    @staticmethod
    def export(solutions, days, filename="rozpis_pro_lekare.html"):
        with open(filename, "w", encoding="utf-8") as f:
            f.write("<html><head><meta charset='utf-8'><title>Rozpisy</title>")
            f.write("<style>body{font-family:Arial;}table{border-collapse:collapse;margin-bottom:20px;}th,td{border:1px solid #333;padding:6px;}</style></head><body>")
            f.write(f"<h1>Nalezené rozpisy služeb (celkem: {len(solutions)})</h1>")
            for i, sol in enumerate(solutions[:50], 1):
                f.write(f"<h3>Rozpis #{i}</h3><table><tr><th>Den</th><th>Denní (12h)</th><th>Noční (12h)</th></tr>")
                for d in range(days):
                    den = ", ".join(sol.get((d, 0), []))
                    noc = ", ".join(sol.get((d, 1), []))
                    f.write(f"<tr><td>Den {d + 1}</td><td>{den}</td><td>{noc}</td></tr>")
                f.write("</table>")
            f.write("</body></html>")
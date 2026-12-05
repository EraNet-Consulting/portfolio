# Operations tooling portfolio

Built with [Claude Code](https://claude.com/claude-code): I define the problem and what done looks like, Claude Code writes the implementation, and I test it against real work.

Small internal-tool demos for service and operations teams. Everything here runs on
**synthetic sample data** for a fictional company ("Kestrel Bay Systems").

| Project | What it does | Run |
|---|---|---|
| [`task-dashboard`](task-dashboard) | Task pipeline by status, technician workload, status-vs-age heatmap, stale-task list | `python app.py` -> http://127.0.0.1:5001 |
| [`site-health`](site-health) | Ranked queue of sites that keep faulting, with a recommended next action | `python app.py` -> http://127.0.0.1:5002 |
| [`management-dashboard`](management-dashboard) | Pipeline, wins, win rate, margin, top job types and clients, quiet quotes | `python app.py` -> http://127.0.0.1:5003 |
| [`dispatch-desk`](dispatch-desk) | Field job dispatch: Find Best Slot (task_scheduler.py), Skills matrix, Today runsheet, swimlane Calendar, Dashboard | `python app.py` -> http://127.0.0.1:5004 |
| [`parcel-desk`](parcel-desk) | Deliveries with delivery comments, supplier Returns, 100x150mm Delivery/Return labels | `python app.py` -> http://127.0.0.1:5005 |
| [`campaign-desk`](campaign-desk) | Lapsed-client health check campaign: find clients, personal text, review and send, results | `python app.py` -> http://127.0.0.1:5006 |
| [`billing-desk`](billing-desk) | Quarterly and yearly card billing: before and after process, migrate-a-client walkthrough, failed-payment follow-up with drafted messages, results | `python app.py` -> http://127.0.0.1:5007 |
| [`report-converter`](report-converter) | Report PDFs into a master workbook (feeds `site-health`) | `python make_sample_pdfs.py && python convert.py` |

**Live demos** run in the browser on any device (no install): <https://eranet-consulting.github.io/portfolio/>.
They are static copies of the apps below, built by `python scripts/build_static.py` into `site/demos/`. Re-run it after changing an app or the sample data.

Windows: double-click `run.bat` inside either folder (creates a venv on first run).

Using your own data: set `DEMO_XLSX` to a workbook with the same columns as the sample in `data/`.

## Layout

- `demo_data/generate.py`: seeded generator that writes the sample workbooks (`python demo_data/generate.py`)
- `site/`: the static portfolio page, published with GitHub Pages
- `scripts/check_no_real_data.py`: fails CI if forbidden names or secrets appear (edit `FORBIDDEN` first)

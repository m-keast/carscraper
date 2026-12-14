"""Entry point.

    python main.py          -> launches the Tkinter window
    python main.py --cli    -> runs once from the command line using the defaults below
"""
import sys

from carscraper.models import Query
from carscraper.runner import run


def run_cli():
    # TODO: optionally add argparse flags for each Query field
    q = Query(
        zip_code="04103",
        radius=150,
        max_price=18000,
        max_miles=110000,
        min_year=2018,
        models=["Outback", "RAV4", "CR-V", "CX-5", "Forester", "Crosstrek"],
        sources=["AutoTempest"],
    )
    path = run(q, log=print)
    print("Wrote", path)


def main():
    if "--cli" in sys.argv:
        run_cli()
    else:
        from carscraper.ui.app import launch
        launch()


if __name__ == "__main__":
    main()

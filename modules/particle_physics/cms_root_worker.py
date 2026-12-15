import csv
import json
import math
import hashlib

from array import array
from pathlib import Path

import ROOT


ROOT.gROOT.SetBatch(True)

version = ROOT.gROOT.GetVersion().replace("/", ".")

assert version == "6.40.04"

source = Path("stable_dimuons.csv")

categories = (
    "all",
    "opposite_sign",
    "screened",
    "screened_opposite_sign"
)

output = ROOT.TFile.Open("cms_dimuons.root", "RECREATE")

assert output and not output.IsZombie()

histograms = {
    name: ROOT.TH1D(
        name,
        f"{name};Dimuon mass (GeV/c^{{2}});Events",
        1200, 0.0, 120.0
    )
    for name in categories
}

tree = ROOT.TTree("events", "CMS dimuon reconstruction")

fields = {
    "row_id": array("i", [0]),
    "run": array("i", [0]),
    "event": array("q", [0]),
    "mass_gev": array("d", [0]),
    "published_mass_gev": array("d", [0]),
    "absolute_error_gev": array("d", [0]),
    "opposite_sign": array("i", [0]),
    "screening_passed": array("i", [0]),
    "quality_mask": array("i", [0])
}

for name, value in fields.items():

    leaf = {
        "i": "I", "q": "L", "d": "D"
    }[value.typecode]

    tree.Branch(name, value, f"{name}/{leaf}")


def read_events():

    with source.open(newline="") as stream:

        reader = csv.DictReader(stream)

        for index, row in enumerate(reader, 1):

            flags = row["quality_flags"].split(";")
            mask = 0

            for flag in flags:

                if flag == "":
                    continue

                if flag == "collision_energy_budget_exceeded":
                    mask |= 1

                elif flag == "mass_reference_difference":
                    mask |= 2

                else:
                    raise ValueError("Unknown quality flag")

            values = {
                "row_id": int(row["row_id"]),
                "run": int(row["run"]),
                "event": int(row["event"]),
                "mass_gev": float(row["mass_gev"]),
                "published_mass_gev": float(
                    row["published_mass_gev"]
                ),
                "absolute_error_gev": float(
                    row["absolute_error_gev"]
                ),
                "opposite_sign": int(row["opposite_sign"]),
                "screening_passed": int(row["screening_passed"]),
                "quality_mask": mask
            }

            assert values["row_id"] == index

            assert all(
                math.isfinite(values[key])
                and values[key] >= 0
                for key in (
                    "mass_gev",
                    "published_mass_gev",
                    "absolute_error_gev"
                )
            )

            assert values["opposite_sign"] in (0, 1)
            assert values["screening_passed"] in (0, 1)

            assert values["screening_passed"] == int(mask == 0)

            yield values


flagged = 0

for event in read_events():

    for name, value in event.items():
        fields[name][0] = value

    assert tree.Fill() > 0

    mass = event["mass_gev"]
    opposite = event["opposite_sign"]
    screened = event["screening_passed"]

    histograms["all"].Fill(mass)

    if opposite:
        histograms["opposite_sign"].Fill(mass)

    if screened:

        histograms["screened"].Fill(mass)

        if opposite:
            histograms["screened_opposite_sign"].Fill(mass)

    else:
        flagged += 1

assert tree.GetEntries() == 100000

assert tree.Write() > 0

for histogram in histograms.values():
    assert histogram.Write() > 0

output.Close()

print("=== ROOT NATIVE READBACK ===")

stored = ROOT.TFile.Open("cms_dimuons.root", "READ")

assert stored and not stored.IsZombie()

tree = stored.Get("events")

assert tree and tree.GetEntries() == 100000

for index, expected in enumerate(read_events()):

    assert tree.GetEntry(index) > 0

    for name, value in expected.items():

        observed = getattr(tree, name)

        assert observed == value, (index, name)

summary = {}

for name in categories:

    histogram = stored.Get(name)

    assert histogram
    assert histogram.GetNbinsX() == 1200

    counts = [
        int(histogram.GetBinContent(i))
        for i in range(1, 1201)
    ]

    underflow = int(histogram.GetBinContent(0))
    overflow = int(histogram.GetBinContent(1201))
    entries = int(histogram.GetEntries())

    assert sum(counts) + underflow + overflow == entries

    summary[name] = {
        "counts": counts,
        "underflow": underflow,
        "overflow": overflow,
        "entries": entries
    }

# Scientific spectrum generated from actual CMS data.
canvas = ROOT.TCanvas("canvas", "CMS dimuons", 1400, 800)
canvas.SetLogy()

all_events = stored.Get("all")
selected = stored.Get("screened_opposite_sign")

all_events.SetStats(False)
selected.SetStats(False)

all_events.SetLineColor(ROOT.kGray + 2)
selected.SetLineColor(ROOT.kBlue + 1)

all_events.SetLineWidth(2)
selected.SetLineWidth(2)

all_events.SetMinimum(0.5)

all_events.SetTitle(
    "CMS 2010 dimuon spectrum;"
    "Invariant mass (GeV/c^{2});Events / 0.1 GeV"
)

all_events.Draw("HIST")
selected.Draw("HIST SAME")

legend = ROOT.TLegend(0.58, 0.75, 0.89, 0.88)
legend.AddEntry(all_events, "All dimuon pairs", "l")
legend.AddEntry(selected, "Screened opposite-sign pairs", "l")
legend.Draw()

canvas.SaveAs("cms_mass_spectrum.png")

stored.Close()


def checksum(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


report = {
    "instrument": "ROOT",
    "instrument_version": version,
    "source_csv_sha256": checksum(source),
    "tree_entries": 100000,
    "flagged_tree_entries": flagged,
    "histograms": summary,
    "root_file_sha256": checksum("cms_dimuons.root"),
    "spectrum_png_sha256": checksum("cms_mass_spectrum.png"),
    "tree_readback_verified": True,
    "histogram_readback_verified": True
}

Path("root_analysis.json").write_text(
    json.dumps(report, indent=2, allow_nan=False) + "\n"
)

print("ROOT TTree entries:", tree.GetEntries()
      if False else report["tree_entries"])

print("Flagged entries preserved:", flagged)
print("ROOT histogram count:", len(summary))
print("ROOT native readback: PASS")

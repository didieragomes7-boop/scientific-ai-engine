import csv
import sys
import json
import math
import hashlib
import statistics

from array import array
from pathlib import Path

import ROOT


ROOT.gROOT.SetBatch(True)

version = ROOT.gROOT.GetVersion()

print("ROOT version:", version)

assert version.replace("/", ".") == "6.40.04"

source = Path("geant4_events.csv")

with source.open(newline="") as stream:
    rows = list(csv.DictReader(stream))

expected_events = int(sys.argv[1])
assert 100 <= expected_events <= 1000
assert len(rows) == expected_events

events = []

for index, row in enumerate(rows, 1):

    event_id = int(row["event_id"])
    energy = float(row["energy_deposit_mev"])
    steps = int(row["steps"])

    assert event_id == index
    assert math.isfinite(energy) and energy >= 0
    assert steps > 0

    events.append((event_id, energy, steps))

deposits = [event[1] for event in events]

bins = 100
upper = max(2.0, float(math.ceil(max(deposits)) + 1))

output = ROOT.TFile.Open("detector_analysis.root", "RECREATE")

assert output and not output.IsZombie()

histogram = ROOT.TH1D(
    "energy_deposition",
    "Muon energy deposition in silicon;Energy (MeV);Events",
    bins, 0.0, upper
)

tree = ROOT.TTree("events", "Geant4 silicon detector events")

event_id = array("i", [0])
energy = array("d", [0.0])
steps = array("i", [0])

tree.Branch("event_id", event_id, "event_id/I")
tree.Branch("energy_deposit_mev", energy, "energy_deposit_mev/D")
tree.Branch("steps", steps, "steps/I")

for identifier, deposit, count in events:

    event_id[0] = identifier
    energy[0] = deposit
    steps[0] = count

    assert tree.Fill() > 0
    histogram.Fill(deposit)

assert tree.Write() > 0
assert histogram.Write() > 0

output.Close()

print("=== ROOT FILE READBACK ===")

stored = ROOT.TFile.Open("detector_analysis.root", "READ")

assert stored and not stored.IsZombie()

tree = stored.Get("events")
histogram = stored.Get("energy_deposition")

assert tree and histogram

assert tree.GetEntries() == len(events)
assert histogram.GetEntries() == len(events)

for index, expected in enumerate(events):

    assert tree.GetEntry(index) > 0

    observed = (
        int(tree.event_id),
        float(tree.energy_deposit_mev),
        int(tree.steps)
    )

    assert observed == expected, index

assert histogram.GetBinContent(0) == 0
assert histogram.GetBinContent(bins + 1) == 0
assert histogram.Integral() == len(events)

mean = float(histogram.GetMean())
stddev = float(histogram.GetStdDev())

assert math.isclose(
    mean, statistics.mean(deposits),
    rel_tol=1e-10, abs_tol=1e-12
)

assert math.isclose(
    stddev, statistics.pstdev(deposits),
    rel_tol=1e-10, abs_tol=1e-12
)



histogram_data = []

for index in range(1, bins + 1):

    histogram_data.append({
        "bin": index,
        "lower_mev": float(histogram.GetBinLowEdge(index)),
        "upper_mev": float(
            histogram.GetBinLowEdge(index)
            + histogram.GetBinWidth(index)
        ),
        "count": int(histogram.GetBinContent(index))
    })

assert sum(b["count"] for b in histogram_data) == len(events)

stored.Close()

root_path = Path("detector_analysis.root")

report = {
    "analysis_method": "root_detector_analysis_v1",
    "instrument": "ROOT",
    "instrument_version": version,
    "source_instrument": "Geant4",
    "source_csv_sha256": hashlib.sha256(
        source.read_bytes()
    ).hexdigest(),
    "root_file_sha256": hashlib.sha256(
        root_path.read_bytes()
    ).hexdigest(),
    "event_count": len(events),
    "histogram_bins": bins,
    "histogram_range_mev": [0.0, upper],
    "mean_mev": mean,
    "population_stddev_mev": stddev,
    "sample_stddev_mev": statistics.stdev(deposits),
    "median_mev": statistics.median(deposits),
    "minimum_mev": min(deposits),
    "maximum_mev": max(deposits),
    "total_mev": math.fsum(deposits),
    "histogram": histogram_data,
    "tree_readback_verified": True,
    "histogram_readback_verified": True,
    "independent_statistics_verified": True
}

Path("analysis.json").write_text(
    json.dumps(report, indent=2, allow_nan=False) + "\n"
)

print("Analyzed events:", len(events))
print("Histogram bins:", bins)
print("Mean (MeV):", mean)
print("Population standard deviation (MeV):", stddev)
print("Sample standard deviation (MeV):",
      report["sample_stddev_mev"])
print("Total deposit (MeV):", report["total_mev"])
print("ROOT file:", root_path.resolve())
print("ROOT SHA256:", report["root_file_sha256"])
print("ROOT file size:", root_path.stat().st_size, "bytes")
print("TTree readback: PASS")
print("Histogram readback: PASS")
print("Independent statistics: PASS")
print("Geant4-to-ROOT analysis: PASS")

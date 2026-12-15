# Large Computational Collider

## EXP 049 — Inventory, Qualification and Interoperability of Scientific Visualization Instruments

**Project:** Large Computational Collider (LCC)  
**Experiment:** EXP 049 — Scientific Graphics Inventory  
**Experimental reference date:** December 15, 2026  
**Language:** English  
**Document revision:** 1.0  
**Status:** Local technical report pending final documentary qualification  
**Protected baseline:** `3ba9efbf4f011d7f364cdfb5c01da03d9d8df4ff`

---

## 01. Executive Summary

Experiment EXP 049 establishes the initial scientific
and technical foundations of the visualization
infrastructure intended for the Large Computational
Collider.

The investigation covers technology discovery,
qualification within isolated software environments,
numerical validation of represented scientific data,
interoperability between instruments, and functional
coexistence of CUDA scientific computing with
GPU-accelerated graphics.

The principal experimental results include:

- 17 registered capabilities, including
  14
  qualified within their initial experimental scope.
- 48 verified quantum graphics artifacts.
- 14 scientific three-dimensional archives.
- 15 verified VTK rendering artifacts.
- 3 qualified scientific data bridges.
- 98,304
  simulated quantum measurement shots in benchmark G.2.
- 24/24 exact pixel-by-pixel
  comparisons between isolated and concurrent rendering.
- Five preserved Python environments.
- Nine documented architectural proposals.

These results demonstrate the initial experimental
feasibility of the principal visualization components.
They do not establish full industrial qualification
or comprehensive cross-platform compatibility.

## 02. Scientific Context and Objectives

The LCC is a scientific computational infrastructure
project based on specialized instruments, validation
mechanisms, and traceable scientific data exchanges.

Its scientific baseline, designated Point Zero,
is maintained independently of the visualization
experiments.

EXP 049 supports the development of four complementary
components:

- LCC Scientific Engine.
- LCC Adaptive Computing.
- LCC Scientific Visualization.
- LCC Studio.

The target architecture also includes three interfaces:
LCC Terminal, LCC Studio, and LCC Server.

This investigation concerns the experimental
qualification of graphical components and data
exchanges rather than the implementation of the
complete target architecture.

## 03. Hardware and Software Platform

The reference experimental platform uses Windows
and Linux WSL2, with a WSLg graphical session.

| Component | Experimental configuration |
|---|---|
| Processor | Intel Core i5-11400F, 6 cores / 12 threads |
| GPU | NVIDIA GeForce RTX 3060 Ti |
| Nominal VRAM | 8 GiB |
| Observed NVIDIA driver | 610.88 |
| Main Python version | 3.12.3 |
| Geant4 | 11.4.3 |
| ROOT | 6.40.04 |
| Qiskit | 2.6.3 |
| Qiskit Aer GPU | 0.18.4 |
| VTK | 9.7.2 |
| PyVista | 0.49.3 |
| PyVistaQt | 0.14.1 |
| Qt | 6.12.1 |
| VTK OpenGL | 4.6 |
| EGL | 1.5 |
| Hardware rendering | Mesa D3D12 / NVIDIA |

Five Python environments were used:

1. Scientific production environment.
2. Quantum visualization environment.
3. Native Qt graphics environment.
4. VTK / PyVista scientific environment.
5. Integrated Qt / VTK environment.

Geant4 and HEP laboratory environments are also
maintained separately.

The reference workstation does not define the
hardware limits of future LCC versions.

## 04. Qualification Methodology

The experimental methodology follows these principles:

1. Isolation of experimental software dependencies.
2. Preservation of the Point Zero scientific baseline.
3. Analytical reference solutions where applicable.
4. Numerical verification of scientific results.
5. Identification of the actual graphics renderer.
6. Archival of scientific data in native formats.
7. SHA-256 integrity verification.
8. Negative controls and documented limitations.
9. Offline revalidation of archived evidence.

Performance measurements are descriptive rather
than universal performance guarantees.

Integrity checks establish correspondence with
available reference artifacts. A SHA-256 digest
alone does not establish scientific authenticity
or institutional origin.

## 05. Geant4 Visualization

The Geant4 reference experiment uses a silicon
detector placed inside a cubic vacuum world.

| Parameter | Value |
|---|---|
| World dimensions | 200 x 200 x 200 mm |
| Detector dimensions | 100 x 100 x 1 mm |
| Primary particle | Negative muon |
| Initial kinetic energy | 1 GeV |
| Physics list | FTFP_BERT |
| Reference events | 5 |
| Total energy deposit | 2.009006162249 MeV |
| Mean energy deposit | 0.401801232450 MeV |

Native visualization was achieved using the
ToolsSG TSG_X11_GLES driver.

The CSV files produced with and without visualization
were identical byte for byte in the tested case.

This establishes that no alteration of the archived
reference results was detected for this specific
experimental configuration.

Independent identification of the hardware renderer
used by Geant4 remains pending.

**Evidence:** EXP 049-B.3, G.0 registry, H.0 index.

## 06. ROOT / REve / JSROOT

ROOT was used to analyze the five energy deposits
obtained from Geant4.

A ten-bin histogram covering the range from 0 to
1 MeV was generated, saved in a native ROOT archive,
and read back for verification.

The investigated capabilities include:

- Scientific histogram analysis and visualization.
- Native ROOT scientific archives.
- Web visualization through THttpServer and JSROOT.
- Geometry representation using TGeo.
- REve visualization and detector selection.

The experimental web server was accessed locally.

Explicit selection configuration made the REve
detector selectable. TEve and REve library availability
was also investigated.

The detector geometry was reconstructed manually.
Automatic GDML transfer and complete Geant4 particle
trajectory import were not qualified in this experiment.

**Evidence:** EXP 049-C.2 through C.4, G.0 registry,
and G.1 interoperability bridge.

## 07. Qiskit Visualization

The quantum visualization environment was qualified
independently of the scientific production environment.

The experimental scope includes:

- Superposition, Bell, and five-qubit GHZ circuits.
- Local quantum-state visualization using Bloch spheres.
- Measurement distributions and probabilities.
- Density matrices and relative phases.
- QPY quantum circuit archives.
- NPZ numerical matrix archives.

The reference experiments include 12,288 simulated
measurement shots distributed across three circuits.

The D.2 through D.5 visualization experiments contain
48 verified artifacts.

| Format | Count |
|---|---:|
| PNG | 22 |
| SVG | 22 |
| QPY | 3 |
| NPZ | 1 |

A pure Bell state and a statistical mixture were
also compared. Their measurement distributions in
the Z basis are identical in the reference case,
while their quantum coherences differ.

Z-basis measurements alone therefore cannot
establish all properties of the quantum state.

No execution on a physical QPU was performed
within this graphics qualification experiment.

**Primary evidence:** D.6 qualification report.

## 08. Qt / PySide6 / OpenGL

The native interface was qualified using Qt and
PySide6 within a Wayland graphical session.

Two OpenGL rendering configurations were identified:

- Mesa llvmpipe software rendering.
- D3D12 hardware rendering associated with the RTX 3060 Ti.

The graphics contexts and framebuffers were
subjected to numerical controls.

The native graphics prototype contains
6 scientific views and
4 qualified interaction categories.

These include zoom operations, fitting the view,
and scientific metadata inspection.

User confirmation and subsequent navigation
were also tested.

PNG display was qualified. Native SVG visual
fidelity was not qualified.

**Primary evidence:** E.6 qualification report.

## 09. VTK / PyVista and Scientific 3D Visualization

### 09.1. Geometry and Meshes

A reference cube was qualified using eight vertices,
twelve triangles, a surface area of 24, and an
enclosed volume of 8.

Spherical meshes were subsequently used to investigate
convergence toward analytical geometric quantities.

| Resolution | Relative area error | Relative volume error |
|---|---:|---:|
| 16 | 1.818400% | 3.615216% |
| 32 | 0.448733% | 0.896204% |
| 64 | 0.111346% | 0.222615% |

An Euler characteristic of two was verified
for all three closed spherical meshes.

The observations are consistent with approximately
second-order convergence over the investigated
resolutions. They do not establish a general
convergence theorem for arbitrary meshes.

### 09.2. Scalar Fields

An analytical Gaussian field was sampled on a
structured grid of 41 x 41 x 41 points.

- Grid points: 68,921.
- Volume cells: 64,000.
- Normalized spatial spacing: 0.05.
- Gaussian parameter sigma: 0.4.

The measured relative integration error was
0.03463212%.

Scalar interpolation, slicing, and isosurface
extraction were qualified.

Offscreen volume rendering used the
vtkOpenGLGPUVolumeRayCastMapper on the D3D12
renderer associated with the RTX 3060 Ti.

### 09.3. Vector Fields

The analytical reference vector field is:

v(x,y,z) = (-y, x, 0.15).

Its divergence is zero and its curl is (0, 0, 2).

Three streamlines were computed using a
fourth-order Runge-Kutta integrator.

| Streamline | Maximum position error |
|---|---:|
| 1 | 2.968601227709e-08 |
| 2 | 3.256588133929e-08 |
| 3 | 3.829684170605e-08 |

Four synthetic detector trajectories were used
to qualify three positive intersection controls
and one negative control with no intersection.

These trajectories are geometric reference data,
not particle tracks transported by Geant4.

### 09.4. Interactive Integration

Qt / PyVistaQt / VTK integration was demonstrated
using QOpenGLWidget and vtkGenericOpenGLRenderWindow
within a Wayland session.

Three scientific scenes were qualified:

- Spherical mesh.
- Silicon detector with synthetic trajectories.
- Helical streamlines.

Camera rotation, zoom, and reset operations produced
measurable numerical changes in the framebuffer.

The F.6 audit revalidated 14 scientific
archives and 15 rendering artifacts,
as well as an additional Studio window capture.

**Primary evidence:** F.6 qualification report.

## 10. Scientific Data Interoperability

The G.0 capability registry distinguishes
three qualification states.

| Status | Count |
|---|---:|
| QUALIFIED_INITIAL_SCOPE | 14 |
| PREVIOUSLY_OBSERVED | 2 |
| PLANNED | 1 |

The experimental exchange contract uses versioned
JSON metadata and specialized scientific formats.

| Producer | Consumer | Formats |
|---|---|---|
| Geant4 | ROOT | CSV, JSON, ROOT |
| Qiskit Aer | Qiskit Graphics | JSON, QPY |
| VTK / PyVista | LCC Studio | VTP, VTI |

All three scientific data bridges and eleven
exchange payloads satisfied the G.1 protocol.

The Geant4-to-ROOT bridge reproduced the contents
of the historical reference histogram.

The quantum data bridge verified three QPY circuits
and 12,288 simulated measurement shots.

The VTK-to-Studio bridge verified numerical
equivalence of coordinates, connectivity, and
scientific data arrays across four datasets.

An intentionally corrupted payload was rejected
in memory without modifying the original file.

This qualification applies to the documented
payloads and scientific controls. Automatic
selection of exchange formats and instruments
has not been demonstrated.

**Primary evidence:** G.0 and G.1 reports.

## 11. Hardware Compatibility and GPU Concurrency

Benchmark G.2 compares three experimental conditions:

1. Isolated CUDA quantum simulation.
2. Isolated VTK volume rendering.
3. Concurrent execution of both workloads.

The quantum workload consists of a 24-qubit
GHZ circuit using double-precision statevector
simulation, with twelve executions of 4,096 shots
per computing condition.

The graphics workload uses the reference Gaussian
volume and 24 camera positions per rendering
condition.

The theoretical statevector size is 256 MiB,
excluding additional runtime allocations.

### 11.1. Descriptive Performance

| Workload | Isolated median | Concurrent median | Time overhead |
|---|---:|---:|---:|
| CUDA | 103.2822 ms | 107.2079 ms | 3.8009% |
| VTK | 20.6284 ms | 23.2856 ms | 12.8808% |

These measurements were collected on a single
reference platform, using one isolated and one
concurrent run per workload.

They must not be interpreted as universal
thresholds for a future resource scheduler.

### 11.2. Reproducibility

- Measured quantum executions: 24.
- Simulated measurement shots:
  98,304.
- Exact seeded count matches: 12/12.
- Archived graphics frames: 48.
- Exact pixel-by-pixel comparisons: 24/24.
- Maximum mean absolute pixel error: 0.

### 11.3. Concurrency and Resources

| Indicator | Observation |
|---|---:|
| Workload interval overlap | 1.091686496 s |
| Host-call overlap | 0.559658426 s |
| Overlapping operation pairs | 29 |
| Concurrent telemetry samples | 11 |
| Maximum observed VRAM usage | 1,463 MiB |
| Minimum observed free VRAM | 6,562 MiB |

Functional coexistence of the two workloads was
demonstrated under the tested conditions.

The timing intervals correspond to host-side
operations. Simultaneous execution of GPU kernels
has not been established.

Memory telemetry is sampled and applies to the
device as a whole. The true peak memory usage
was not established.

**Primary evidence:** G.2 and G.3 reports.

## 12. Architecture and Technical Decisions

Nine architectural proposals are registered.
Their status remains PROPOSED.

| Reference | Proposal |
|---|---|
| ADR-049-001 | Preserve specialized scientific instruments |
| ADR-049-002 | Use Qt / PySide6 for Studio |
| ADR-049-003 | Use VTK / PyVista / PyVistaQt for scientific 3D |
| ADR-049-004 | Preserve native scientific formats |
| ADR-049-005 | Maintain runtime environment isolation |
| ADR-049-006 | Maintain an evidence-driven capability registry |
| ADR-049-007 | Investigate shared GPU scheduling |
| ADR-049-008 | Provide future adaptive fallback mechanisms |
| ADR-049-009 | Protect stable scientific releases |

The target architecture separates scientific,
graphical, and decision-making responsibilities.

The future LCC Adaptive Computing component should
discover hardware resources dynamically, estimate
task-specific requirements, verify admissibility,
and select appropriate execution strategies.

The characteristics of the reference workstation
must not become arbitrary limitations imposed
on other users.

The global adaptive scheduler and automatic
graphics instrument selection are not implemented
by EXP 049.

## 13. Limitations and Known Issues

| Reference | Limitation |
|---|---|
| BUG-E001 | Missing XCB dependencies; Wayland workaround |
| BUG-E002 | Initial software rendering; qualified D3D12 configuration |
| BUG-E003 | Native SVG visual fidelity not qualified |
| BUG-E004 | Confirmation regression corrected and retested |
| BUG-F001 | Observed non-blocking EGL warnings |
| BUG-F002 | OpenGL error 1282 during RGBA buffer queries; open |
| BUG-F003 | Future extract_surface behavior warning; open |

Additional scientific and architectural limitations
include:

- Automatic Geant4 geometry import not qualified.
- Transfer of genuine Geant4 particle tracks not qualified.
- Geant4 hardware renderer not independently identified.
- VTK volume rendering embedded in Qt not qualified.
- Concurrent CUDA and embedded Qt rendering not tested.
- VTK software rendering fallback not qualified.
- Independent mouse interaction instrumentation not performed.
- GPU saturation behavior not qualified.
- Comprehensive cross-platform compatibility not qualified.
- No physical QPU demonstration within EXP 049.
- Exhaustive visual fidelity not established.

The historical G.3 protocol contains a conditional
assertion with no effective validation behavior.
The two subsequent assertions nevertheless perform
the relevant source digest checks.

The original historical script is preserved
without rewriting.

## 14. Traceability and Reproducibility

Stage H.0 consolidated
156 indexed files,
representing 12,725,408 bytes.

The consolidation includes seven qualification
report snapshots and two architectural documents.

Historical phases A, B, and C have incomplete
documentary coverage:

- Phase A: no historical directory found using
  the applied search pattern.
- Phase B: one directory found without a global
  historical SHA-256 manifest.
- Phase C: three directories found without global
  historical SHA-256 manifests.

Available individual evidence artifacts were
verified against consolidated reference records.

This does not constitute an exhaustive audit
of every historical raw log.

The offline audits G.3 and H.0 did not replay
the interactive graphics experiments.

### Primary Experimental Sources

| Phase | Reference report |
|---|---|
| D6 | `quantum_graphics_qualification.json` |
| E6 | `native_graphics_qualification.json` |
| F6 | `scientific_3d_qualification.json` |
| G0 | `scientific_graphics_registry.json` |
| G1 | `scientific_interoperability.json` |
| G2 | `hardware_compatibility.json` |
| G3 | `graphics_compatibility_qualification.json` |
| G3 | `architectural_decisions.json` |
| G3 | `resource_policy_draft.json` |

Experimental facts file digest:

`4a0ebd236d2aa9e9490a5c07708b0ca0d93f2d735839358c869e19d75a8c782b`

Evidence index digest:

`070f32844429b669667aab296223f6ed9af348e741b3fcaab20beb5ab0496f6c`

All five Python environments were verified
through dependency inventory comparisons.

The Point Zero commit was preserved.

Raw logs potentially containing personal
information or temporary session identifiers
are not intended for automatic publication.

## 15. Future Development

Potential subsequent development stages include:

1. Review and approval of architectural proposals.
2. Adaptive management of computational resources.
3. CPU, GPU, and memory admission policies.
4. Scientific instrument selection mechanisms.
5. Development of LCC Scientific Visualization.
6. Progressive integration of LCC Studio.
7. Development of Terminal and Server interfaces.
8. Cross-platform and robustness testing.
9. Qualification using real scientific datasets.

Development priorities should be guided by
scientific requirements, hardware constraints,
and experimental evidence.

## 16. Scientific Conclusion

EXP 049 establishes the initial feasibility
of a modular scientific visualization infrastructure
within the Large Computational Collider.

The experimental results demonstrate the ability
to represent quantum states, geometries, scientific
fields, and volumetric data using specialized
instruments.

Scientific data exchange across isolated environments
and functional coexistence of CUDA and VTK workloads
have been qualified under defined experimental
conditions.

These results provide a technical foundation
for subsequent LCC development.

They do not establish a complete product, a universal
adaptive scheduler, or an industrially qualified
scientific infrastructure.

The Point Zero baseline remains intact.

---

**End of the English technical report.**

**Publication:** not performed.  
**Final documentary qualification:** pending H.3.  
**Architectural decisions:** proposed, not approved.

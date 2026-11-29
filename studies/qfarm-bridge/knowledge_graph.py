"""Seminar knowledge graph with provenance.

Node contents below were transcribed by the app author and have NOT been
checked against the talks/papers: every node starts `verified=False` with no
evidence.  Cross-seminar links are explicit objects that say who asserts them.
"""
from __future__ import annotations

from typing import List, Literal, Optional

from pydantic import BaseModel, Field, field_validator, model_validator


# Node fields a quote can support. Evidence is per field, not per node: a quote about phase immunity
# says nothing about, say, the platform's modality.
TRACKED_FIELDS = (
    "platform.modality",
    "platform.degrees_of_freedom",
    "platform.regime",
    "formalism.hamiltonian_type",
    "formalism.key_operators",
    "formalism.symmetries_or_invariants",
    "bottlenecks.dominant_errors",
    "bottlenecks.solved_bottleneck",
    "bottlenecks.open_bottleneck",
)


class Evidence(BaseModel):
    source_url: str
    quote: Optional[str] = None
    locator: Optional[str] = None  # slide number, timestamp, page
    supports: List[str] = Field(default_factory=list)  # entries of TRACKED_FIELDS this quote backs

    @field_validator("supports")
    @classmethod
    def _known_fields(cls, v):
        bad = [x for x in v if x not in TRACKED_FIELDS]
        if bad:
            raise ValueError(f"unknown field(s) {bad}; expected entries of TRACKED_FIELDS")
        return v


class PhysicalPlatform(BaseModel):
    modality: str
    degrees_of_freedom: List[str]
    regime: str


class MathematicalFormalism(BaseModel):
    hamiltonian_type: str
    key_operators: List[str]
    symmetries_or_invariants: List[str]


class NoiseAndBottlenecks(BaseModel):
    dominant_errors: List[str]
    solved_bottleneck: str
    open_bottleneck: str


class SimulationHooks(BaseModel):
    recommended_backend: Literal["qutip", "stim"]
    state_space: str
    tunable_parameters: List[str]


class PhysicsNode(BaseModel):
    kind: Literal["seminar", "paper"] = "seminar"
    seminar_id: str
    speaker: str
    date: str
    title: str
    platform: PhysicalPlatform
    formalism: MathematicalFormalism
    bottlenecks: NoiseAndBottlenecks
    simulation: SimulationHooks
    evidence: List[Evidence] = Field(default_factory=list)
    notes: str = ""

    @property
    def verified(self) -> bool:
        return len(self.evidence) > 0

    @property
    def supported_fields(self) -> List[str]:
        got = {f for e in self.evidence for f in e.supports}
        return [f for f in TRACKED_FIELDS if f in got]

    @property
    def unsupported_fields(self) -> List[str]:
        got = set(self.supported_fields)
        return [f for f in TRACKED_FIELDS if f not in got]


class BottleneckLink(BaseModel):
    """A claimed relation between one seminar's solved item and another's open item."""
    solver_id: str
    target_id: str
    asserted_by: Literal["speaker", "app_author"]
    rationale: str
    testable_in_sandbox: bool = False


class KnowledgeGraph(BaseModel):
    nodes: List[PhysicsNode]
    links: List[BottleneckLink] = Field(default_factory=list)

    @model_validator(mode="after")
    def _links_reference_nodes(self):
        ids = {n.seminar_id for n in self.nodes}
        if len(ids) != len(self.nodes):
            raise ValueError("duplicate seminar_id")
        for l in self.links:
            if l.solver_id not in ids or l.target_id not in ids:
                raise ValueError(f"link references unknown node: {l.solver_id} -> {l.target_id}")
            if l.solver_id == l.target_id:
                raise ValueError("a node cannot link to itself")
        return self

    def node(self, seminar_id: str) -> PhysicsNode:
        return next(n for n in self.nodes if n.seminar_id == seminar_id)


KOLLAR_NODE = PhysicsNode(
    seminar_id="qfarm_2026_11_11_kollar",
    speaker="Alicia Kollár (University of Maryland)",
    date="Nov 11, 2026",
    title="Topological Photon Pumping & Multi-Tone Metrology in Modulated Circuit-QED",
    platform=PhysicalPlatform(
        modality="superconducting_circuit_qed",
        degrees_of_freedom=["microwave_resonators", "transmon_couplers"],
        regime="continuous_variable_bosonic",
    ),
    formalism=MathematicalFormalism(
        hamiltonian_type="Floquet_modulated_Jaynes_Cummings",
        key_operators=["a_dag", "a", "sigma_z"],
        symmetries_or_invariants=["synthetic_dimension_winding", "phase_drift_invariance"],
    ),
    bottlenecks=NoiseAndBottlenecks(
        dominant_errors=["residual_amplitude_modulation", "1/f_flux_phase_drift", "cavity_loss_kappa"],
        solved_bottleneck="single_shot_readout_under_control_phase_error",
        open_bottleneck="scaling_multi_tone_pump_to_large_resonator_lattices",
    ),
    simulation=SimulationHooks(
        recommended_backend="qutip",
        state_space="bosonic_fock",
        tunable_parameters=["modulation_freq_omega", "pump_amplitude_eps", "kappa_loss"],
    ),
    notes=(
        "Transcribed by the app author from the talk; no source attached. The Kollár-group paper arXiv:2512.03138 "
        "(see PDH_PAPER_NODE) is about PDH qubit readout and does not mention Floquet modulation, topological "
        "photon pumping or 1/f flux noise, so those fields are not supported by it. One quick web search did not "
        "find a Q-FARM listing for this talk; that is weak evidence, not proof it did not happen."
    ),
)

PDH_URL = "https://arxiv.org/abs/2512.03138"
PDH_PAPER_NODE = PhysicsNode(
    kind="paper",
    seminar_id="arxiv_2512_03138_pdh_readout",
    speaker="I. Adisa, W. C. Lee, K. C. Cox, A. J. Kollár (University of Maryland)",
    date="arXiv v2, 19 Dec 2025",
    title="The Pound-Drever-Hall Method for Superconducting-Qubit Readout",
    platform=PhysicalPlatform(
        modality="superconducting_transmon_with_readout_resonator",
        degrees_of_freedom=["transmon_qubit", "readout_resonator", "three_coherent_microwave_tones"],
        regime="dispersive_cQED_classical_coherent_probe_heterodyne_detection",
    ),
    formalism=MathematicalFormalism(
        hamiltonian_type="Dispersive_Jaynes_Cummings",
        key_operators=["a_dag", "a", "sigma_z"],
        symmetries_or_invariants=[
            "common_mode_phase_invariance_of_PDH_error_signal",
            "scissors_phase_invariance_to_common_and_differential_mode",
        ],
    ),
    bottlenecks=NoiseAndBottlenecks(
        dominant_errors=[
            "generator_phase_drift",
            "path_length_drift",
            "digitizer_timing_error",
            "sideband_imbalance_from_JPA_gain_profile",
        ],
        solved_bottleneck="heterodyne_readout_sensitivity_to_common_mode_phase_drift",
        open_bottleneck="no_SNR_gain_without_a_cryogenic_square_law_detector",
    ),
    simulation=SimulationHooks(
        recommended_backend="qutip",
        state_space="three_tone_classical_fields_with_dispersive_qubit_shift",
        tunable_parameters=["modulation_freq_f_m", "chi_over_kappa", "sideband_ratio", "alpha_common", "beta_differential"],
    ),
    evidence=[
        Evidence(source_url=PDH_URL, locator="Main text, Intro",
                 quote="consists of three copropagating tones",
                 supports=["platform.degrees_of_freedom"]),
        Evidence(source_url=PDH_URL, locator="Supplement S2.1",
                 quote="the Jaynes-Cummings Hamiltonian in Eq. S1 can be approximated",
                 supports=["formalism.hamiltonian_type"]),
        Evidence(source_url=PDH_URL, locator="Supplement S2.4",
                 quote="PDH-style readout is immune to the common-mode component of all of these error processes "
                       "and only sensitive to the differential-mode component",
                 supports=["formalism.symmetries_or_invariants", "bottlenecks.solved_bottleneck"]),
        Evidence(source_url=PDH_URL, locator="Supplement S3",
                 quote="unequal amplification of the two sidebands due to an asymmetric JPA gain profile",
                 supports=["bottlenecks.dominant_errors"]),
        Evidence(source_url=PDH_URL, locator="Supplement S5 / Fig. S7",
                 quote="An actual improvement in SNR will require a cryogenic square-law detector",
                 supports=["bottlenecks.open_bottleneck"]),
        Evidence(source_url=PDH_URL, locator="Fig. S7 caption",
                 quote="inherits all the noise associated with conventional heterodyne readout",
                 supports=["bottlenecks.open_bottleneck"]),
    ],
    notes="Model in pdh.py. The paper does not mention squeezing, entanglement or learning.",
)

JIANG_NODE = PhysicsNode(
    seminar_id="qfarm_2026_11_04_jiang",
    speaker="Liang Jiang (University of Chicago)",
    date="Nov 4, 2026",
    title="Entanglement-Enhanced Learning of Quantum Systems",
    platform=PhysicalPlatform(
        modality="superconducting_circuit_qed",
        degrees_of_freedom=["bosonic_modes", "ancilla_qubits"],
        regime="continuous_variable_bosonic",
    ),
    formalism=MathematicalFormalism(
        hamiltonian_type="Gaussian_displacement_and_squeezing_channels",
        key_operators=["D(alpha)", "S(r)", "X_theta"],
        symmetries_or_invariants=["symplectic_unitarity", "exponential_sample_scaling"],
    ),
    bottlenecks=NoiseAndBottlenecks(
        dominant_errors=["LO_phase_drift", "bosonic_photon_loss", "homodyne_inefficiency"],
        solved_bottleneck="exponential_sample_complexity_advantage_in_CV_learning",
        open_bottleneck="fragility_of_squeezed_readout_to_local_oscillator_phase_noise",
    ),
    simulation=SimulationHooks(
        recommended_backend="qutip",
        state_space="bosonic_fock",
        tunable_parameters=["squeeze_r", "kappa_loss", "phase_drift_std"],
    ),
)

GRAPH = KnowledgeGraph(
    nodes=[KOLLAR_NODE, PDH_PAPER_NODE, JIANG_NODE],
    links=[
        BottleneckLink(
            solver_id=PDH_PAPER_NODE.seminar_id,
            target_id=JIANG_NODE.seminar_id,
            asserted_by="app_author",
            rationale=(
                "PDH removes dependence on absolute phase, which may address the LO-phase-noise fragility that "
                "the Jiang node lists as open. UNVERIFIED PREMISE: that open problem is the app author's "
                "transcription of the talk; the Jiang node has no source attached. "
                "DERIVED HERE, not in either source: for ideal heterodyne detection (vacuum noise only) the gain "
                "from squeezing a tone is capped at 3 dB (pdh.squeezing_gain); real amplifier noise lowers it. "
                "Neither source makes this connection."
            ),
            testable_in_sandbox=True,
        )
    ],
)

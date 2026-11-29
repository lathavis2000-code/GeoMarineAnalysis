"""Seminar knowledge graph with provenance.

Every node carries evidence (a quote, where it came from, and which node fields it backs).
Fields with no quote are listed as such rather than implied to be checked.  Cross-seminar links say
who asserts them.  Evidence types:
  paper_text        verbatim from the paper text, checked by string match when the PR was written
  paper_abstract    verbatim from the abstract only (the paper body was not read)
  slide_screenshot  text read off a slide screenshot supplied by the user (not machine-checked)
Talk contents beyond the supplied slides come from a user-supplied, unverified summary and carry no quote.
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


EvidenceType = Literal["paper_text", "paper_abstract", "slide_screenshot"]


class Evidence(BaseModel):
    source_url: str
    quote: Optional[str] = None
    locator: Optional[str] = None  # slide title, section, page
    evidence_type: EvidenceType = "paper_text"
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


PDH_URL = "https://arxiv.org/abs/2512.03138"
ROBUST_URL = "https://arxiv.org/abs/2608.21512"
OH_URL = "https://arxiv.org/abs/2402.18809"
KOLLAR_VIDEO = "https://www.youtube.com/watch?v=tZRa7QjPJns"
JIANG_VIDEO = "https://www.youtube.com/watch?v=9F4bmuuTEnE"
NOT_ESTABLISHED = "not_established_in_sources"

KOLLAR_NODE = PhysicsNode(
    seminar_id="qfarm_2026_11_11_kollar",
    speaker="Alicia Kollár (University of Maryland)",
    date="Nov 11, 2026",
    title="Modulated Circuit-QED Systems",
    platform=PhysicalPlatform(
        modality="superconducting_circuit_qed",
        degrees_of_freedom=["microwave_resonators", "transmon_couplers"],
        regime="continuous_variable_bosonic",
    ),
    formalism=MathematicalFormalism(
        hamiltonian_type="Floquet_modulated_Jaynes_Cummings",
        key_operators=["a_dag", "a", "sigma_z"],
        symmetries_or_invariants=["common_mode_phase_invariance", "scissors_phase_invariance"],
    ),
    bottlenecks=NoiseAndBottlenecks(
        dominant_errors=["global_phase", "modulation_phase", "sideband_imbalance", "path_length_fluctuations"],
        solved_bottleneck="systematic_error_sensitivity_of_PDH_cavity_metrology",
        open_bottleneck=NOT_ESTABLISHED,
    ),
    simulation=SimulationHooks(
        recommended_backend="qutip",
        state_space="bosonic_fock",
        tunable_parameters=["modulation_freq_omega", "pump_amplitude_eps", "kappa_loss"],
    ),
    evidence=[
        Evidence(source_url=KOLLAR_VIDEO, evidence_type="slide_screenshot",
                 locator="Slide 'Readout Methods for Superconducting Qubits' (screenshot supplied by user)",
                 quote="Readout Methods for Superconducting Qubits",
                 supports=["platform.modality"]),
        Evidence(source_url=KOLLAR_VIDEO, evidence_type="slide_screenshot",
                 locator="Slide 'Robust Cavity Metrology Beyond PDH' (screenshot supplied by user)",
                 quote="Second derivative of phase",
                 supports=["formalism.symmetries_or_invariants"]),
        Evidence(source_url=KOLLAR_VIDEO, evidence_type="slide_screenshot",
                 locator="Slide 'Robust Cavity Metrology Beyond PDH', table (screenshot supplied by user)",
                 quote="Systematic Error Syndromes",
                 supports=["bottlenecks.dominant_errors", "bottlenecks.solved_bottleneck"]),
    ],
    notes=(
        "Channel title: 'Modulated Circuit-QED Systems'. A user-supplied, unverified summary says the talk has two "
        "projects: a topologically protected photon pump and robust cavity metrology (synthetic PDH, scissors phase). "
        "The supplied slides cover only the metrology part, so the Floquet / photon-pump fields have no quote. "
        "'synthetic_dimension_winding', '1/f_flux_phase_drift' and 'cavity_loss_kappa' from the earlier "
        "transcription are not supported by the slides or papers and were removed; the old 'open bottleneck' "
        "(scaling the pump to lattices) is not established in any source."
    ),
)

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

ROBUST_PAPER_NODE = PhysicsNode(
    kind="paper",
    seminar_id="arxiv_2608_21512_robust_cavity_metrology",
    speaker="I. Adisa, W. C. Lee, Y. Huang, N. Schine, K. C. Cox, A. J. Kollár",
    date="arXiv, 21 Aug 2026",
    title="Robust cavity metrology beyond the limits of Pound-Drever-Hall",
    platform=PhysicalPlatform(
        modality="microwave_and_optical_cavities_with_superconducting_qubit",
        degrees_of_freedom=["cavity", "three_tone_probe", "transmon_qubit"],
        regime="classical_coherent_three_tone_interrogation",
    ),
    formalism=MathematicalFormalism(
        hamiltonian_type="not_stated_in_abstract",
        key_operators=[],
        symmetries_or_invariants=["optimal_linear_combination_of_three_tone_phases"],
    ),
    bottlenecks=NoiseAndBottlenecks(
        dominant_errors=["residual_amplitude_modulation", "demodulation_phase_error", "sideband_imbalance"],
        solved_bottleneck="systematic_offsets_of_PDH",
        open_bottleneck=NOT_ESTABLISHED,
    ),
    simulation=SimulationHooks(
        recommended_backend="qutip",
        state_space="three_tone_classical_fields",
        tunable_parameters=["sideband_imbalance", "demodulation_phase"],
    ),
    evidence=[
        Evidence(source_url=ROBUST_URL, evidence_type="paper_abstract", locator="Abstract",
                 quote="PDH is known to suffer from systematic offsets due to residual amplitude modulation "
                       "and demodulation-phase errors",
                 supports=["bottlenecks.dominant_errors"]),
        Evidence(source_url=ROBUST_URL, evidence_type="paper_abstract", locator="Abstract",
                 quote="eliminates significant systematic-error sensitivities of PDH",
                 supports=["bottlenecks.solved_bottleneck", "formalism.symmetries_or_invariants"]),
        Evidence(source_url=ROBUST_URL, evidence_type="paper_abstract", locator="Abstract",
                 quote="showing insensitivity to sideband imbalance and demodulation phase",
                 supports=["bottlenecks.solved_bottleneck"]),
        Evidence(source_url=ROBUST_URL, evidence_type="paper_abstract", locator="Abstract",
                 quote="single-shot readout of a cavity-coupled superconducting qubit",
                 supports=["platform.modality"]),
    ],
    notes="Only the abstract was read. This is the paper cited on the talk's 'Robust Cavity Metrology Beyond PDH' slide.",
)

JIANG_NODE = PhysicsNode(
    seminar_id="qfarm_2026_11_04_jiang",
    speaker="Liang Jiang (University of Chicago)",
    date="Nov 4, 2026",
    title="Entanglement-Enhanced Learning",
    platform=PhysicalPlatform(
        modality="superconducting_circuit_qed",
        degrees_of_freedom=["bosonic_modes", "ancilla_qubits"],
        regime="continuous_variable_bosonic",
    ),
    formalism=MathematicalFormalism(
        hamiltonian_type="Gaussian_displacement_and_squeezing_channels",
        key_operators=["displacement_operators", "TMSV(r)", "characteristic_function_lambda_beta"],
        symmetries_or_invariants=["exponential_sample_separation_in_number_of_modes"],
    ),
    bottlenecks=NoiseAndBottlenecks(
        dominant_errors=["photon_loss", "phase_noise", "crosstalk"],
        solved_bottleneck="exponential_sample_complexity_advantage_in_CV_learning",
        open_bottleneck=NOT_ESTABLISHED,
    ),
    simulation=SimulationHooks(
        recommended_backend="qutip",
        state_space="bosonic_fock",
        tunable_parameters=["squeeze_r", "kappa_loss", "phase_drift_std"],
    ),
    evidence=[
        Evidence(source_url=JIANG_VIDEO, evidence_type="slide_screenshot",
                 locator="Slide 'Entanglement Enhanced Learning (EEL) with Quantum Advantage in Random "
                         "Displacement Channel Estimation' (screenshot supplied by user)",
                 quote="Random Displacement Channel Estimation",
                 supports=["platform.regime", "formalism.hamiltonian_type"]),
        Evidence(source_url=JIANG_VIDEO, evidence_type="slide_screenshot",
                 locator="Same slide, THM 1 (screenshot supplied by user)",
                 quote="using two-mode squeezed vacuum state",
                 supports=["formalism.key_operators"]),
        Evidence(source_url=JIANG_VIDEO, evidence_type="slide_screenshot",
                 locator="Same slide, THM 2 (screenshot supplied by user)",
                 quote="Any entanglement free learning (EFL) protocol",
                 supports=["formalism.symmetries_or_invariants", "bottlenecks.solved_bottleneck"]),
    ],
    notes=(
        "Channel title: 'Entanglement-Enhanced Learning'. The slides cite PRL 133, 230604 (2024); see the "
        "Oh et al. paper node. The earlier 'open bottleneck' (fragility of squeezed readout to local-oscillator "
        "phase noise) was the app author's premise: neither the slides nor the paper states it, and the paper "
        "reports the advantage robust to the 1-2 degree phase noise it tests. The dominant errors come from that "
        "paper. Not in the screenshots: the SPAM / crosstalk / ancilla and IBM-hardware results from a "
        "user-supplied summary."
    ),
)

OH_PAPER_NODE = PhysicsNode(
    kind="paper",
    seminar_id="arxiv_2402_18809_oh_displacement_channel",
    speaker="Oh, Chen, Wong, Zhou, Huang, Nielsen, Liu, Neergaard-Nielsen, Andersen, Jiang, Preskill",
    date="arXiv v2, 16 Oct 2024 (PRL 133, 230604 per the talk slide)",
    title="Entanglement-enabled advantage for learning a bosonic random displacement channel",
    platform=PhysicalPlatform(
        modality="optical_bosonic_modes",
        degrees_of_freedom=["bosonic_modes", "ancillary_quantum_memory"],
        regime="continuous_variable_bosonic",
    ),
    formalism=MathematicalFormalism(
        hamiltonian_type="random_displacement_channel_with_Gaussian_states_and_measurements",
        key_operators=["displacement_operators", "two_mode_squeezed_vacuum", "Bell_measurement"],
        symmetries_or_invariants=["exponential_separation_in_sample_complexity"],
    ),
    bottlenecks=NoiseAndBottlenecks(
        dominant_errors=["photon_loss", "phase_noise", "crosstalk"],
        solved_bottleneck="exponential_sample_separation_for_learning_random_displacement_channels",
        open_bottleneck=NOT_ESTABLISHED,
    ),
    simulation=SimulationHooks(
        recommended_backend="qutip",
        state_space="n_mode_bosonic_fock",
        tunable_parameters=["squeeze_r", "photon_loss", "phase_noise_std"],
    ),
    evidence=[
        Evidence(source_url=OH_URL, locator="Abstract",
                 quote="quantum entanglement can provide an exponential advantage in learning properties of a "
                       "bosonic continuous-variable (CV) system",
                 supports=["platform.regime", "bottlenecks.solved_bottleneck"]),
        Evidence(source_url=OH_URL, locator="Abstract",
                 quote="if the $n$ modes are not entangled with an ancillary quantum memory",
                 supports=["platform.degrees_of_freedom"]),
        Evidence(source_url=OH_URL, locator="Abstract",
                 quote="must be sampled a number of times exponential in",
                 supports=["formalism.symmetries_or_invariants"]),
        Evidence(source_url=OH_URL, locator="Introduction",
                 quote="using only Gaussian input state preparation and measurements",
                 supports=["formalism.hamiltonian_type"]),
        Evidence(source_url=OH_URL, locator="Introduction",
                 quote="by analyzing the effects of photon loss, phase noise, and crosstalk",
                 supports=["bottlenecks.dominant_errors"]),
        Evidence(source_url=OH_URL, locator="Introduction",
                 quote="the most common noise sources in optical platforms",
                 supports=["platform.modality"]),
        Evidence(source_url=OH_URL, locator="Supplement, phase-noise discussion (Fig. S1)",
                 quote="the effect is not very significant",
                 supports=["bottlenecks.dominant_errors"]),
    ],
    notes=(
        "Its phase-noise examples use Gaussian standard deviations of 1 and 2 degrees ('not very significant' at "
        "2 degrees). That noise acts on the input-state phases, not on a local-oscillator drift, so it does not test "
        "the drift range (up to ~0.5 rad) explored in the simulator. Only parts of the paper were read."
    ),
)

GRAPH = KnowledgeGraph(
    nodes=[KOLLAR_NODE, PDH_PAPER_NODE, ROBUST_PAPER_NODE, JIANG_NODE, OH_PAPER_NODE],
    links=[
        BottleneckLink(
            solver_id=PDH_PAPER_NODE.seminar_id,
            target_id=JIANG_NODE.seminar_id,
            asserted_by="app_author",
            rationale=(
                "SPECULATION by the app author: PDH-style phase immunity might matter if squeezed or entangled "
                "readouts met large phase drift. Neither source says phase drift limits Jiang's scheme: the Oh et "
                "al. paper reports the advantage robust to the 1-2 degree phase noise it tests, and the theorems "
                "on the talk slide contain no phase term. "
                "DERIVED HERE, not in either source: for ideal heterodyne detection (vacuum noise only) the gain "
                "from squeezing a tone is capped at 3 dB (pdh.squeezing_gain); real amplifier noise lowers it. "
                "Neither source makes this connection."
            ),
            testable_in_sandbox=True,
        )
    ],
)

"""Seminar knowledge graph with provenance.

Node contents below were transcribed by the app author and have NOT been
checked against the talks/papers: every node starts `verified=False` with no
evidence.  Cross-seminar links are explicit objects that say who asserts them.
"""
from __future__ import annotations

from typing import List, Literal, Optional

from pydantic import BaseModel, Field, model_validator


class Evidence(BaseModel):
    source_url: str
    quote: Optional[str] = None
    locator: Optional[str] = None  # slide number, timestamp, page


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
    seminar_id: str
    speaker: str
    date: str
    title: str
    platform: PhysicalPlatform
    formalism: MathematicalFormalism
    bottlenecks: NoiseAndBottlenecks
    simulation: SimulationHooks
    evidence: List[Evidence] = Field(default_factory=list)

    @property
    def verified(self) -> bool:
        return len(self.evidence) > 0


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
    nodes=[KOLLAR_NODE, JIANG_NODE],
    links=[
        BottleneckLink(
            solver_id=KOLLAR_NODE.seminar_id,
            target_id=JIANG_NODE.seminar_id,
            asserted_by="app_author",
            rationale=(
                "Kollár's phase-error-robust readout may address Jiang's open LO-phase-noise fragility. "
                "Neither speaker is recorded as making this connection."
            ),
            testable_in_sandbox=True,
        )
    ],
)

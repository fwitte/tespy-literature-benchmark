"""Building blocks of the ammonia heat pump units.

The subsystems (TESPy :code:`Subsystem`) only hold the topology. All
specifications are set by the unit blocks of the paper modules, on the
components and connections the subsystems expose as attributes. A
:code:`Subsystem` cannot hold user defined equations, the subsystems that
need one create it in :code:`create_network` and the unit blocks add it to
the network.

The refrigerant cycle of a complete unit is a unit block
(:py:class:`Unit`). The cycles differ between the papers (superheaters, low
stage desuperheater, oil-flooded compressors), so every paper module writes
out its own: :code:`hp21.OneStageUnit`, :code:`hp21.TwoStageUnit`,
:code:`hp19.OneStageUnit`, :code:`hp19.TwoStageUnit`,
:code:`hp19.TwoStageUnitDSHL`, :code:`hp18.TwoStageUnit` and
:code:`hp18.TwoStageUnitSplitDSHH`.

Ports
-----
:code:`FloodedEvaporator`
    in1: refrigerant from the expansion valve, in2: heat source,
    out1: saturated vapour, out2: heat source.
:code:`CompressorWithHeatLoss`
    in1: suction, out1: discharge after the heat loss, power_in1: grid.
:code:`OilFloodedCompressor`
    in1: suction, out1: discharge, out2: oil to the oil cooler,
    power_in1: grid.
:code:`OpenIntercooler`
    in1: low-stage discharge, in2: high pressure liquid after the valve,
    out1: saturated liquid, out2: saturated vapour.
"""
from tespy.components import Compressor
from tespy.components import DropletSeparator
from tespy.components import Drum
from tespy.components import HeatExchanger
from tespy.components import Merge
from tespy.components import Motor
from tespy.components import ParallelFlowHeatExchanger
from tespy.components import SimpleHeatExchanger
from tespy.components import Source
from tespy.components import Subsystem
from tespy.connections import Connection
from tespy.connections import PowerConnection
from tespy.tools import UserDefinedEquation


def heat_loss_func(ude):
    """EES model of the papers: h_2 = h_2w - f_Q (h_2w - h_1)."""
    suction, discharge_adiabatic, discharge = ude.conns
    f_loss = ude.params["f_loss"]
    return (
        discharge.h.val_SI - suction.h.val_SI
        - (1 - f_loss) * (discharge_adiabatic.h.val_SI - suction.h.val_SI)
    )


def heat_loss_dependents(ude):
    return [c.h for c in ude.conns]


def geometric_mean_func(ude):
    """Intermediate pressure: geometric mean of evaporation and condensation
    pressure, or a fixed value (p_fixed in Pa) with the same structure, so
    that a switch between both does not change the equation system."""
    intermediate, low, high = ude.conns
    if ude.params["p_fixed"] is not None:
        return intermediate.p.val_SI - ude.params["p_fixed"]
    return intermediate.p.val_SI ** 2 - low.p.val_SI * high.p.val_SI


def geometric_mean_dependents(ude):
    return [c.p for c in ude.conns]


class Unit:
    """Refrigerant cycle of one heat pump unit.

    A unit block creates its components and refrigerant connections as
    named attributes, adds them to the network and sets the specifications
    of its cycle in :code:`set_specifications`. The plant connects the
    secondary streams to its heat exchangers and sets their specifications
    on the water side. The labels start with :code:`hp<number>`.

    For the results and the pinch targets every unit has the tables

    - :code:`states`: state name -> refrigerant connection,
    - :code:`compressor_stages`: "single", "low" or "high" -> compressor
      subsystem,
    - :code:`sink_side`: name -> heat exchanger to the district heating
      water,
    - :code:`hot_streams`: list of (heat exchanger, hot inlet, hot outlet),

    and the two-stage units :code:`intermediate` (the inlet of the open
    intercooler), :code:`intermediate_pressure` (the equation that sets its
    pressure) and, if there is one, :code:`low_stage_desuperheater` (the
    heat exchanger and its refrigerant outlet).
    """

    intermediate = None
    intermediate_pressure = None
    low_stage_desuperheater = None


class FloodedEvaporator(Subsystem):
    """Evaporator with a separator drum and natural circulation."""

    def __init__(self, label):
        self.num_in = 2
        self.num_out = 2
        super().__init__(label)

    def create_network(self):
        self.drum = Drum("drum")
        self.evaporator = HeatExchanger("evaporator")

        self.refrigerant_in = Connection(self.inlet, "out1", self.drum, "in1", label="refrigerant in")
        self.evaporator_in = Connection(self.drum, "out1", self.evaporator, "in2", label="evaporator in")
        self.evaporator_out = Connection(self.evaporator, "out2", self.drum, "in2", label="evaporator out")
        self.vapour_out = Connection(self.drum, "out2", self.outlet, "in1", label="vapour out")
        self.source_in = Connection(self.inlet, "out2", self.evaporator, "in1", label="source in")
        self.source_out = Connection(self.evaporator, "out1", self.outlet, "in2", label="source out")
        self.add_conns(
            self.refrigerant_in, self.evaporator_in, self.evaporator_out,
            self.vapour_out, self.source_in, self.source_out
        )


class CompressorWithHeatLoss(Subsystem):
    """Compressor with motor and a heat loss as a share of the shaft work."""

    def __init__(self, label):
        self.num_in = 1
        self.num_out = 1
        self.num_power_in = 1
        super().__init__(label)

    def create_network(self):
        self.compressor = Compressor("compressor")
        self.heat_loss = SimpleHeatExchanger("heat loss")
        self.motor = Motor("motor")

        self.suction = Connection(self.inlet, "out1", self.compressor, "in1", label="suction")
        self.discharge_adiabatic = Connection(
            self.compressor, "out1", self.heat_loss, "in1", label="discharge adiabatic"
        )
        self.discharge = Connection(self.heat_loss, "out1", self.outlet, "in1", label="discharge")
        self.add_conns(self.suction, self.discharge_adiabatic, self.discharge)

        self.power_in = PowerConnection(self.inlet, "power_out1", self.motor, "power_in", label="power in")
        self.shaft = PowerConnection(self.motor, "power_out", self.compressor, "power", label="shaft")
        self.add_conns(self.power_in, self.shaft)

        self.heat_loss_equation = UserDefinedEquation(
            f"{self.label} heat loss", heat_loss_func, heat_loss_dependents,
            conns=[self.suction, self.discharge_adiabatic, self.discharge],
            params={"f_loss": None}, infer_composition=False
        )


class OilFloodedCompressor(Subsystem):
    """Screw compressor with oil injection: the oil leaves the compressor in
    thermal equilibrium with the refrigerant and goes to the oil cooler."""

    def __init__(self, label):
        self.num_in = 1
        self.num_out = 2
        self.num_power_in = 1
        super().__init__(label)

    def create_network(self):
        self.compressor = Compressor("compressor")
        self.oil_contact = ParallelFlowHeatExchanger("oil contact")
        self.oil_inlet = Source("oil inlet")
        self.motor = Motor("motor")

        self.suction = Connection(self.inlet, "out1", self.compressor, "in1", label="suction")
        self.discharge_adiabatic = Connection(
            self.compressor, "out1", self.oil_contact, "in1", label="discharge adiabatic"
        )
        self.discharge = Connection(self.oil_contact, "out1", self.outlet, "in1", label="discharge")
        self.oil_in = Connection(self.oil_inlet, "out1", self.oil_contact, "in2", label="oil in")
        self.oil_out = Connection(self.oil_contact, "out2", self.outlet, "in2", label="oil out")
        self.add_conns(
            self.suction, self.discharge_adiabatic, self.discharge,
            self.oil_in, self.oil_out
        )

        self.power_in = PowerConnection(self.inlet, "power_out1", self.motor, "power_in", label="power in")
        self.shaft = PowerConnection(self.motor, "power_out", self.compressor, "power", label="shaft")
        self.add_conns(self.power_in, self.shaft)


class OpenIntercooler(Subsystem):
    """Open intercooler of a two-stage cycle: the low-stage discharge
    bubbles through the liquid from the high pressure valve."""

    def __init__(self, label):
        self.num_in = 2
        self.num_out = 2
        super().__init__(label)

    def create_network(self):
        self.merge = Merge("merge", num_in=2)
        self.separator = DropletSeparator("separator")

        self.low_stage_in = Connection(self.inlet, "out1", self.merge, "in1", label="low stage in")
        self.liquid_in = Connection(self.inlet, "out2", self.merge, "in2", label="liquid in")
        self.mixture = Connection(self.merge, "out1", self.separator, "in1", label="mixture")
        self.liquid_out = Connection(self.separator, "out1", self.outlet, "in1", label="liquid out")
        self.vapour_out = Connection(self.separator, "out2", self.outlet, "in2", label="vapour out")
        self.add_conns(
            self.low_stage_in, self.liquid_in, self.mixture, self.liquid_out,
            self.vapour_out
        )

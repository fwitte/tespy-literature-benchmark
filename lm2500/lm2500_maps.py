"""Two-shaft aero-derivative gas turbine LM2500+ after Haglind and Elmegaard
(2009), part load with component maps (Section 4.2).

Topology and design specifications are those of :code:`lm2500.py`. At part
load the GasTurb maps of Figs. 5 to 10 (:code:`map_data.py`), scaled to the
design point (:code:`maps.py`), replace the turbine constants. Compressor and
compressor turbine share the speed of the gas generator, the power turbine
runs at constant speed. The electrical power sets the load, inlet mass flow,
pressure ratio, combustor outlet temperature, gas generator speed and the
isentropic efficiencies are results.
"""
from lm2500 import ComplexGasTurbine
from lm2500 import SimpleGasTurbine
from maps import CompressorTurbine
from maps import design_beta
from maps import MapCompressor
from maps import PowerTurbine

from tespy.tools import UserDefinedEquation


def spool_speed_func(ude):
    compressor, turbine = ude.comps
    return compressor.speed.val_SI - turbine.speed.val_SI


def spool_speed_dependents(ude):
    compressor, turbine = ude.comps
    return [compressor.speed, turbine.speed]


class ComponentMaps:
    """Machines with maps and their part-load specifications."""

    compressor_class = MapCompressor
    compressor_turbine_class = CompressorTurbine
    power_turbine_class = PowerTurbine

    def set_part_load_specifications(self):
        """Component maps and generator part-load efficiency instead of
        inlet mass flow, pressure ratio, combustor outlet temperature and
        isentropic efficiencies."""
        self.inlet_air.set_attr(m=None)
        self.combustor_outlet.set_attr(T=None)
        # start at the design point of the maps, the map equations have more
        # than one solution near it
        beta = design_beta(self.compressor.pr.val)
        self.compressor.set_attr(speed=1, beta=beta)
        self.compressor.set_attr(pr=None, speed="var", beta="var", offdesign=["map_flow", "map_pr", "map_eta"])
        self.compressor_turbine.set_attr(speed=1)
        self.compressor_turbine.set_attr(speed="var", offdesign=["map_flow", "map_eta"])
        self.power_turbine.set_attr(speed=1, offdesign=["map_flow", "map_eta"])
        for machine in (self.compressor, self.compressor_turbine, self.power_turbine):
            machine.set_attr(design=["eta_s"])
        self.generator.set_attr(design=["eta"], offdesign=["eta_char"])
        self.nw.add_ude(UserDefinedEquation(
            "gas generator speed", spool_speed_func, spool_speed_dependents,
            comps=[self.compressor, self.compressor_turbine]
        ))


class SimpleGasTurbineMaps(ComponentMaps, SimpleGasTurbine):
    """Simple model of Fig. 3 with component maps."""


class ComplexGasTurbineMaps(ComponentMaps, ComplexGasTurbine):
    """Complex model of Fig. 4 with component maps."""

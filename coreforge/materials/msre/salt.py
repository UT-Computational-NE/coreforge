from math import isclose, isfinite
from typing import TypedDict

import openmc

from coreforge.materials.material import Material
from coreforge.materials.u import U


class Salt(Material):
    """Factory for creating materials based on the MSRE fuel salt.

    The default density, salt composition and uranium isotope percentages
    are from Ref. [1]_ Table 4.4, Section 3.2 and Table 3.3, respectively.

    Parameters
    ----------
    density : float
        Density of the salt (g/cm3)
    composition : Salt.Composition, optional
        Formula-unit mole fractions of LiF, BeF2, ZrF4 and UF4, summing to one.
        Defaults to 64.88, 29.27, 5.06 and 0.79 mol%, respectively.
    uranium_enrichment : float or U.Enrichment, optional
        Use the MSRE benchmark isotope percentages when omitted. A scalar
        specifies U-235 wt% for the VERAIn equations in Ref. [2]_. A mapping
        supplies the individual isotope weight percentages directly.
    lithium_enrichment : float
        Li-7 enrichment in wt%. Defaults to 99.995. At 0 or 100 wt%,
        only the lithium isotope with nonzero abundance is included.
    name : str
        The name for the material
    temperature : float
        The temperature of the material (K) Default 900K

    Attributes
    ----------
    composition : Composition
        Formula-unit mole fractions of the salt compounds.
    uranium : U
        Uranium used in UF4. Its enrichment gives the full isotope composition.
    uranium_enrichment : float
        U-235 enrichment of the uranium in the salt (wt%)
    lithium_enrichment : float
        Li-7 enrichment of the lithium in the salt (wt%)

    References
    ----------
    .. [1] M. Fratoni et al., "Molten Salt Reactor Experiment Benchmark Evaluation (Project 16-10240)",
           2020. https://www.osti.gov/servlets/purl/1617123
    .. [2] S. Palmtag, "VERAIn User's Manual", ORNL/SPR-2022-2509, Section 3.3,
           2022. https://info.ornl.gov/sites/publications/Files/Pub179530.pdf
    """

    class Composition(TypedDict):
        """ TypedDict class for MSRE Salt Compositions
        """
        LiF:  float
        BeF2: float
        ZrF4: float
        UF4:  float

    @staticmethod
    def default_uranium_enrichment() -> U.Enrichment:
        """Return the MSRE uranium isotope weight percentages from Ref. [1]_ Table 3.3."""
        return {'U234': 0.320, 'U235': 31.355, 'U236': 0.132, 'U238': 68.193}

    @property
    def composition(self) -> Composition:
        return self._composition

    @property
    def uranium(self) -> U:
        return self._uranium

    @property
    def uranium_enrichment(self) -> float:
        return self.uranium.enrichment.get('U235', 0.0)

    @property
    def lithium_enrichment(self) -> float:
        return self._lithium_enrichment


    def __init__(self,
                 density:            float = 2.3275,
                 composition:        Composition | None = None,
                 uranium_enrichment: float | U.Enrichment | None = None,
                 lithium_enrichment: float = 99.995,
                 name:               str = 'Salt',
                 temperature:        float = 900.):

        assert temperature >= 0., f"temperature = {temperature}"
        if density <= 0.0 or not isfinite(density):
            raise ValueError("Fuel salt density must be positive.")
        if not 0.0 <= lithium_enrichment <= 100.0:
            raise ValueError("Li-7 enrichment must be between 0 and 100 wt%.")

        compounds = ('LiF', 'BeF2', 'ZrF4', 'UF4')
        if composition is None:
            composition = {'LiF': 0.6488, 'BeF2': 0.2927, 'ZrF4': 0.0506, 'UF4': 0.0079}
        if (set(composition) != set(compounds)
                or any(x < 0 for x in composition.values())
                or not isclose(sum(composition.values()), 1.0)):
            raise ValueError("Supply nonnegative LiF, BeF2, ZrF4 and UF4 mole fractions summing to one.")

        if uranium_enrichment is None:
            uranium_enrichment = self.default_uranium_enrichment()

        self._composition        = composition.copy()
        self._uranium            = U(enrichment=uranium_enrichment, temperature=temperature)
        self._lithium_enrichment = lithium_enrichment

        lif = openmc.Material()
        lif.add_elements_from_formula('LiF', enrichment=self.lithium_enrichment, enrichment_target='Li7', enrichment_type='wo')
        # OpenMC retains the zero-abundance isotope for pure Li-6 or Li-7.
        if self.lithium_enrichment == 0.0:
            lif.remove_nuclide('Li7')
        elif self.lithium_enrichment == 100.0:
            lif.remove_nuclide('Li6')

        bef2 = openmc.Material()
        bef2.add_elements_from_formula('BeF2')

        zrf4 = openmc.Material()
        zrf4.add_elements_from_formula('ZrF4')

        f    = openmc.Material()
        f.add_element('F', 1.)
        uf4  = openmc.Material.mix_materials([self.uranium.openmc_material, f], [0.2, 0.8], 'ao')

        # OpenMC mixes compound materials by their constituent atom fractions, so
        # convert the requested formula-unit mole fractions before mixing.
        atoms_per_formula_unit = [2, 3, 5, 5]
        atom_fractions         = [self.composition[compound] * num_atoms
                                  for compound, num_atoms in zip(compounds, atoms_per_formula_unit)]
        total_atom_fraction    = sum(atom_fractions)
        atom_fractions         = [fraction / total_atom_fraction for fraction in atom_fractions]

        openmc_material = openmc.Material.mix_materials([lif, bef2, zrf4, uf4], atom_fractions, 'ao')

        openmc_material.set_density('g/cm3', density)
        openmc_material.temperature = temperature
        openmc_material.name = name

        super().__init__(openmc_material)

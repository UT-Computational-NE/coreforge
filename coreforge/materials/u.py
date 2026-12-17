from math import isclose
from numbers import Real
from typing import TypedDict

import openmc

from coreforge.materials.material import Material, ROOM_TEMPERATURE


class U(Material):
    """Factory for creating natural or enriched uranium.

    Parameters
    ----------
    enrichment : float or U.Enrichment, optional
        U-235 enrichment in wt% or an explicit mapping of uranium isotopes to
        weight percentages. If omitted, use OpenMC's natural uranium abundances.
        A scalar gives U-234 and U-236 per Ref. [1]_ Eqs. 4 and 5, with the
        balance assigned to U-238. An explicit mapping must sum to 100 wt%.
        Isotopes omitted from a mapping have zero abundance.
    name : str
        Name of the material.
    temperature : float
        Temperature of the material in Kelvin.
    density : float
        Density of uranium metal in g/cm3. Defaults to 19.1, per Ref. [2]_.

    Attributes
    ----------
    enrichment : U.Enrichment
        Resolved uranium isotope weight percentages.

    References
    ----------
    .. [1] S. Palmtag, "VERAIn User's Manual", ORNL/SPR-2022-2509, Section 3.3,
           pp. 27-28, 2022. https://info.ornl.gov/sites/publications/Files/Pub179530.pdf
    .. [2] PubChem, "Uranium", CID 23989, Section 3.2.6, Density.
           https://pubchem.ncbi.nlm.nih.gov/compound/Uranium
    """

    class Enrichment(TypedDict, total=False):
        """Uranium isotope weight percentages, relative to total uranium."""
        U233: float
        U234: float
        U235: float
        U236: float
        U238: float

    @property
    def enrichment(self) -> Enrichment:
        return self._enrichment.copy()

    @staticmethod
    def resolve_enrichment(enrichment: float | Enrichment | None = None) -> Enrichment:
        """Return the uranium isotope weight percentages for a material or mixture.

        Parameters
        ----------
        enrichment : float or U.Enrichment, optional
            U-235 wt%, explicit isotope wt%, or natural uranium if omitted.

        Returns
        -------
        U.Enrichment
            Isotope weight percentages summing to 100.
        """
        if enrichment is None:
            return {name: 100.0 * fraction
                    for name, fraction, _ in openmc.Element('U').expand(1.0, 'wo')}

        if isinstance(enrichment, Real) and not isinstance(enrichment, bool):
            u235 = float(enrichment)
            u234 = 0.0089 * u235  # Ref. [1]_ Eq. 4
            u236 = 0.0046 * u235  # Ref. [1]_ Eq. 5
            u238 = 100.0 - (u234 + u235 + u236)
            if not 0.0 <= u238 <= 100.0:
                raise ValueError("U-235 enrichment gives invalid isotope percentages under the VERAIn equations.")
            return {'U234': u234, 'U235': u235, 'U236': u236, 'U238': u238}

        if not isinstance(enrichment, dict):
            raise TypeError("Enrichment must be a U-235 weight percentage or a uranium isotope mapping.")
        if not enrichment.keys() <= U.Enrichment.__annotations__.keys():
            raise ValueError("Expected uranium isotopes U233, U234, U235, U236 or U238.")
        if not all(isinstance(w, Real) and not isinstance(w, bool) and 0.0 <= w <= 100.0
                   for w in enrichment.values()):
            raise ValueError("Each uranium isotope weight percentage must be between 0 and 100.")
        if not isclose(sum(enrichment.values()), 100.0):
            raise ValueError("Uranium isotope weight percentages must sum to 100.")
        return enrichment.copy()

    def __init__(self,
                 enrichment:  float | Enrichment | None = None,
                 name:        str = 'U',
                 temperature: float = ROOM_TEMPERATURE,
                 density:     float = 19.1):

        assert temperature >= 0.0, f"temperature = {temperature}"
        assert density > 0.0, f"density = {density}"

        self._enrichment = self.resolve_enrichment(enrichment)
        openmc_material = openmc.Material(name=name)
        openmc_material.temperature = temperature
        openmc_material.set_density('g/cm3', density)
        for nuclide, weight in self._enrichment.items():
            if weight > 0.0:
                openmc_material.add_nuclide(nuclide, weight / 100.0, percent_type='wo')

        super().__init__(openmc_material)

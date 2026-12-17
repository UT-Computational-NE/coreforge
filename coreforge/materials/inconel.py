import openmc

from coreforge.materials.material import Material, ROOM_TEMPERATURE

class Inconel(Material):
    """Factory for creating Inconel Alloy 718.

    The elemental composition is given in weight percent, with nickel
    accounting for the balance. See Ref. [1]_ for the alloy data and
    Ref. [2]_ Table 3 for the weight-percent specification.

    Parameters
    ----------
    name : str
        The name for the material
    temperature : float
        The temperature of the material (K)
    density : float
        The density of the material (g/cm3)

    References
    ----------
    .. [1] MatWeb, "Special Metals INCONEL Alloy 718", accessed June 4, 2024.
           https://www.matweb.com/search/DataSheet.aspx?MatGUID=94950a2d209040a09b89952d45086134
    .. [2] "Composition of Alloy 718 Plate", Table 3.
           https://ntrs.nasa.gov/api/citations/19900017039/downloads/19900017039.pdf#page=62
    """

    def __init__(self,
                 name: str = 'Inconel',
                 temperature: float = ROOM_TEMPERATURE,
                 density: float = 8.19):

        components = {'Al':  0.800,
                       'B':  0.006,
                       'C':  0.080,
                      'Cr': 21.000,
                      'Co':  1.000,
                      'Cu':  0.300,
                      'Fe': 17.000,
                      'Mn':  0.350,
                      'Mo':  3.300,
                      'Ni': 49.134,
                      'Nb':  5.500,
                       'P':  0.015,
                      'Si':  0.350,
                       'S':  0.015,
                      'Ti':  1.150}
        openmc_material = openmc.Material()
        openmc_material.add_components(components, percent_type='wo')
        openmc_material.set_density('g/cm3', density)
        openmc_material.temperature = temperature
        openmc_material.name = name

        super().__init__(openmc_material)

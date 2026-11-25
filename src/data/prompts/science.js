/**
 * Science & Nature banks.
 * Entity tuples: [label, sitelinks, aliases?]
 * Sitelinks are a popularity proxy used only for in-pool ranking.
 */

const elements = [
  ['Hydrogen', 208, ['h']], ['Helium', 195, ['he']], ['Lithium', 145], ['Beryllium', 138],
  ['Boron', 135], ['Carbon', 205, ['c']], ['Nitrogen', 192, ['n']], ['Oxygen', 215, ['o']],
  ['Fluorine', 140], ['Neon', 175, ['ne']], ['Sodium', 158, ['na']], ['Magnesium', 152, ['mg']],
  ['Aluminium', 160, ['aluminum', 'al']], ['Silicon', 170, ['si']], ['Phosphorus', 142, ['p']],
  ['Sulfur', 165, ['sulphur', 's']], ['Chlorine', 160, ['cl']], ['Argon', 158, ['ar']],
  ['Potassium', 155, ['k']], ['Calcium', 156, ['ca']], ['Scandium', 98], ['Titanium', 168, ['ti']],
  ['Vanadium', 100], ['Chromium', 145, ['cr']], ['Manganese', 140, ['mn']], ['Iron', 204, ['fe']],
  ['Cobalt', 148], ['Nickel', 150, ['ni']], ['Copper', 190, ['cu']], ['Zinc', 148, ['zn']],
  ['Gallium', 102], ['Germanium', 100], ['Arsenic', 110], ['Selenium', 105],
  ['Bromine', 138], ['Krypton', 152, ['kr']], ['Rubidium', 100], ['Strontium', 100],
  ['Yttrium', 96], ['Zirconium', 100], ['Niobium', 98], ['Molybdenum', 102, ['mo']],
  ['Technetium', 100], ['Ruthenium', 100], ['Rhodium', 105], ['Palladium', 110],
  ['Silver', 198, ['ag']], ['Cadmium', 105], ['Indium', 100], ['Tin', 148, ['sn']],
  ['Antimony', 100], ['Tellurium', 98], ['Iodine', 145, ['i']], ['Xenon', 150, ['xe']],
  ['Caesium', 105, ['cesium']], ['Barium', 105], ['Lanthanum', 105], ['Cerium', 105],
  ['Praseodymium', 98], ['Neodymium', 100], ['Promethium', 95], ['Samarium', 96],
  ['Europium', 95], ['Gadolinium', 98, ['gd']], ['Terbium', 92], ['Dysprosium', 92],
  ['Holmium', 88], ['Erbium', 88], ['Thulium', 86], ['Ytterbium', 90, ['yb']],
  ['Lutetium', 88], ['Hafnium', 92], ['Tantalum', 90], ['Tungsten', 146, ['wolfram', 'w']],
  ['Rhenium', 88], ['Osmium', 90, ['os']], ['Iridium', 92, ['ir']], ['Platinum', 172, ['pt']],
  ['Gold', 210, ['au']], ['Mercury', 185, ['hg']], ['Thallium', 94], ['Lead', 150, ['pb']],
  ['Bismuth', 138], ['Polonium', 128], ['Astatine', 98], ['Radon', 130, ['rn']],
  ['Francium', 105], ['Radium', 132], ['Actinium', 100], ['Thorium', 130],
  ['Protactinium', 95], ['Uranium', 182, ['u']], ['Neptunium', 120], ['Plutonium', 162, ['pu']],
  ['Americium', 122], ['Curium', 115], ['Berkelium', 100], ['Californium', 118],
  ['Einsteinium', 112], ['Fermium', 108], ['Mendelevium', 105], ['Nobelium', 102],
  ['Lawrencium', 100], ['Rutherfordium', 96], ['Dubnium', 94], ['Seaborgium', 95],
  ['Bohrium', 92], ['Hassium', 90], ['Meitnerium', 88], ['Darmstadtium', 86],
  ['Roentgenium', 84], ['Copernicium', 86], ['Nihonium', 82], ['Flerovium', 84],
  ['Moscovium', 80], ['Livermorium', 80], ['Tennessine', 78], ['Oganesson', 88, ['og']],
];

const moons = [
  ['Titan', 145], ['Europa', 138], ['Io', 132], ['Ganymede', 130], ['Callisto', 122],
  ['Phobos', 118], ['Deimos', 112], ['Enceladus', 108], ['Triton', 105], ['Charon', 98],
  ['Mimas', 86], ['Iapetus', 82], ['Rhea', 78], ['Titania', 74], ['Oberon', 72],
  ['Miranda', 70], ['Ariel', 68], ['Umbriel', 66], ['Dione', 65], ['Tethys', 64],
  ['Hyperion', 60], ['Phoebe', 58], ['Amalthea', 52], ['Nereid', 48], ['Proteus', 44],
  ['Nix', 42], ['Hydra', 41], ['Pan', 38], ['Daphnis', 32], ['Methone', 25],
  ['Despina', 22], ['Puck', 20],
];

const nobelPhysics = [
  ['Albert Einstein', 220, ['einstein']], ['Marie Curie', 210, ['curie']],
  ['Niels Bohr', 180, ['bohr']], ['Werner Heisenberg', 170, ['heisenberg']],
  ['Erwin Schrödinger', 165, ['schrodinger', 'schrödinger']], ['Max Planck', 160, ['planck']],
  ['Richard Feynman', 158, ['feynman']], ['Enrico Fermi', 165, ['fermi']],
  ['Wilhelm Röntgen', 150, ['roentgen', 'röntgen']], ['Paul Dirac', 150, ['dirac']],
  ['J. J. Thomson', 140, ['thomson']], ['Pierre Curie', 140],
  ['Louis de Broglie', 140, ['de broglie', 'broglie']], ['Wolfgang Pauli', 140, ['pauli']],
  ['Chandrasekhar', 130, ['subrahmanyan chandrasekhar']], ['Hans Bethe', 130, ['bethe']],
  ['Steven Weinberg', 130, ['weinberg']], ['Abdus Salam', 110], ['Sheldon Glashow', 110],
  ['Julian Schwinger', 110], ['Sin-Itiro Tomonaga', 100], ['Hideki Yukawa', 110, ['yukawa']],
  ['Max Born', 120, ['born']], ['Niels Bohr', 180], ['Hendrik Lorentz', 120, ['lorentz']],
  ['Pieter Zeeman', 100], ['Henri Becquerel', 120, ['becquerel']], ['Albert Michelson', 120],
  ['Charles Glover Barkla', 90], ['James Franck', 100], ['Gustav Hertz', 120, ['hertz']],
  ['C. V. Raman', 100, ['raman']], ['Arthur Compton', 120, ['compton']], ['C. T. R. Wilson', 110],
  ['Ernest Lawrence', 120, ['lawrence']], ['Lev Landau', 120, ['landau']],
  ['John Bardeen', 120, ['bardeen']], ['Murray Gell-Mann', 120, ['gell-mann']],
  ['Chen-Ning Yang', 110, ['yang']], ['Tsung-Dao Lee', 105, ['lee']],
  ['Arno Penzias', 100], ['Robert Woodrow Wilson', 100],
  ['Peter Higgs', 120, ['higgs']], ['François Englert', 100, ['englert']],
  ['Roger Penrose', 110, ['penrose']], ['Kip Thorne', 100, ['thorne']],
  ['Barry Barish', 90], ['Rainer Weiss', 90], ['Anton Zeilinger', 90],
  ['Alain Aspect', 80], ['John Clauser', 80], ['Andre Geim', 90], ['Konstantin Novoselov', 80],
];

const exoplanets = [
  ['Proxima Centauri b', 90, ['proxima b']], ['TRAPPIST-1e', 85, ['trappist-1 e']],
  ['TRAPPIST-1d', 80], ['TRAPPIST-1f', 78], ['TRAPPIST-1g', 78], ['Kepler-186f', 95],
  ['Kepler-452b', 100, ['earth 2.0']], ['51 Pegasi b', 85, ['dimidium']],
  ['HD 209458 b', 80, ['osiris']], ['Gliese 581g', 75], ['WASP-12b', 70],
  ['55 Cancri e', 80], ['Kepler-22b', 85], ['TOI-700 d', 60], ['K2-18b', 75],
  ['GJ 1214 b', 70], ['PSR B1257+12 b', 60, ['poltergeist']], ['Kepler-16b', 65],
];

export const sciencePrompts = [
  {
    id: 'elements',
    genre: 'Science & Nature',
    icon: '🧪',
    q: 'Name any chemical element.',
    hint: 'All 118 elements are valid — the heavy actinides are where the big jumps hide.',
    entities: elements,
  },
  {
    id: 'solar-moons',
    genre: 'Science & Nature',
    icon: '🪐',
    q: 'Name any moon in the Solar System (excluding Earth’s Moon).',
    hint: '32 are charted here — Jupiter and Saturn dominate the real catalogue of 290.',
    entities: moons,
  },
  {
    id: 'nobel-physics',
    genre: 'Science & Nature',
    icon: '⚛️',
    q: 'Name any Nobel laureate in Physics.',
    hint: '52 laureates are charted — from Röntgen and Einstein to Kip Thorne.',
    entities: nobelPhysics,
  },
  {
    id: 'exoplanets',
    genre: 'Science & Nature',
    icon: '🌍',
    q: 'Name any confirmed exoplanet.',
    hint: '18 worlds are charted here — TRAPPIST, Kepler, and famous hot Jupiters.',
    entities: exoplanets,
  },
];

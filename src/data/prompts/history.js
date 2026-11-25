/** History & myth banks. */

const moonwalkers = [
  ['Neil Armstrong', 185, ['armstrong']], ['Buzz Aldrin', 148, ['aldrin', 'edwin aldrin']],
  ['Alan Shepard', 104, ['shepard']], ['John Young', 82], ['Eugene Cernan', 78, ['gene cernan', 'cernan']],
  ['Pete Conrad', 72, ['charles conrad', 'conrad']], ['Harrison Schmitt', 68, ['jack schmitt', 'schmitt']],
  ['David Scott', 65], ['Charles Duke', 62, ['charlie duke']], ['Alan Bean', 60],
  ['James Irwin', 58, ['jim irwin']], ['Edgar Mitchell', 56],
];

const romanEmperors = [
  ['Augustus', 190, ['octavian', 'gaius octavius']], ['Tiberius', 120], ['Caligula', 140],
  ['Claudius', 120], ['Nero', 160], ['Galba', 70], ['Otho', 55], ['Vitellius', 55],
  ['Vespasian', 100], ['Titus', 95], ['Domitian', 85], ['Nerva', 70], ['Trajan', 140],
  ['Hadrian', 140], ['Antoninus Pius', 80], ['Marcus Aurelius', 150, ['aurelius']],
  ['Commodus', 90], ['Pertinax', 50], ['Didius Julianus', 45], ['Septimius Severus', 85, ['septimius severus']],
  ['Caracalla', 85], ['Geta', 50], ['Macrinus', 45], ['Elagabalus', 70], ['Severus Alexander', 75],
  ['Maximinus Thrax', 55], ['Gordian III', 55], ['Philip the Arab', 55], ['Decius', 55],
  ['Trebonianus Gallus', 40], ['Valerian', 65], ['Gallienus', 60], ['Claudius Gothicus', 50],
  ['Aurelian', 75], ['Tacitus', 50], ['Probus', 50], ['Carus', 40], ['Diocletian', 120],
  ['Maximian', 55], ['Constantius Chlorus', 55], ['Galerius', 55],
  ['Constantine the Great', 160, ['constantine', 'constantine i']], ['Constantine II', 45],
  ['Constans', 40], ['Magnentius', 35], ['Julian', 90, ['julian the apostate']], ['Jovian', 40],
  ['Valentinian I', 55], ['Valens', 50], ['Gratian', 50], ['Theodosius I', 90, ['theodosius']],
  ['Arcadius', 45], ['Honorius', 50], ['Valentinian III', 45], ['Marcian', 35],
  ['Leo I', 45], ['Romulus Augustulus', 60, ['romulus augustus']],
];

export const historyPrompts = [
  {
    id: 'moonwalkers',
    genre: 'History & Myth',
    icon: '🚀',
    q: 'Name any NASA astronaut who walked on the Moon.',
    hint: 'Twelve people walked on it, between Apollo 11 (1969) and Apollo 17 (1972).',
    entities: moonwalkers,
  },
  {
    id: 'roman-emperors',
    genre: 'History & Myth',
    icon: '🏛️',
    q: 'Name any emperor of the Roman Empire (27 BC – AD 476).',
    hint: '57 charted rulers, from Augustus and Nero to Romulus Augustulus.',
    entities: romanEmperors,
  },
];

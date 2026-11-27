/** Food & Sports banks. */

const worldCupWinners = [
  ['Brazil', 290], ['Germany', 285, ['west germany']], ['Italy', 280], ['France', 278],
  ['Argentina', 265], ['Spain', 260], ['England', 245], ['Uruguay', 225],
];

const olympicHostCities = [
  ['Paris', 185], ['London', 190], ['Los Angeles', 180], ['Athens', 180], ['Tokyo', 180],
  ['Berlin', 170], ['Rome', 165], ['Moscow', 165], ['Beijing', 165], ['Sydney', 160],
  ['Rio de Janeiro', 160, ['rio']], ['Barcelona', 160], ['Seoul', 155], ['Munich', 155],
  ['Atlanta', 150], ['Montreal', 150], ['Mexico City', 150], ['Melbourne', 140],
  ['Amsterdam', 140], ['Stockholm', 135], ['Helsinki', 130], ['Antwerp', 120],
  ['St. Louis', 120],
];

export const sportsPrompts = [
  {
    id: 'world-cup-winners',
    genre: 'Food & Sports',
    icon: '⚽',
    q: 'Name any country that has won the FIFA Men’s World Cup.',
    hint: 'Only eight nations have ever lifted the trophy.',
    entities: worldCupWinners,
  },
  {
    id: 'olympic-host-cities',
    genre: 'Food & Sports',
    icon: '🏅',
    q: 'Name any city that has hosted the Summer Olympic Games.',
    hint: 'From Athens 1896 to Paris 2024 — St. Louis and Antwerp are the deep cuts.',
    entities: olympicHostCities,
  },
];

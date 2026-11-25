/** Music banks. */

const beatlesAlbums = [
  ['Sgt. Pepper’s Lonely Hearts Club Band', 185, ['sgt pepper', 'sergeant pepper']],
  ['Abbey Road', 185], ['Revolver', 160], ['The Beatles', 160, ['the white album', 'white album']],
  ['Rubber Soul', 150], ['Let It Be', 150], ['A Hard Day’s Night', 140],
  ['Please Please Me', 130], ['With the Beatles', 125], ['Help!', 130],
  ['Magical Mystery Tour', 130], ['Beatles for Sale', 120], ['Yellow Submarine', 120],
];

export const musicPrompts = [
  {
    id: 'beatles-albums',
    genre: 'Music',
    icon: '🎸',
    q: 'Name any studio album by The Beatles.',
    hint: 'Thirteen UK studio albums, from Please Please Me to Let It Be.',
    entities: beatlesAlbums,
  },
];

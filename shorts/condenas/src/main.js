// La baraja imposible (Condenas Imposibles #1): builds the sets and cast, the shared runtime does the rest.
import { run } from '../../engine/runtime.js';
import { makeChar, CAST } from '../../engine/characters.js';
import * as SETS from './sets.js';
import * as P from './props.js';
import { makeShots } from './shots.js';

run(async (W) => {
  const sets = { casino: await SETS.casino(), court: await SETS.court(), cell: await SETS.cell() };
  const chars = {
    M: makeChar(CAST.MARTA, 1), MP: makeChar(CAST.MARTA_PRESA, 1), MA: makeChar({ ...CAST.PIO, color: '#2a2a3a', acc: '#c0392b', hat: 'pony', hatColor: '#2a1a12' }, 1),
    J: makeChar(CAST.JUEZA, 2), PIO: makeChar(CAST.PIO, 3), G: makeChar(CAST.GUARD, 4),
    X1: makeChar(CAST.EXTRA2, 5), X2: makeChar(CAST.NOBLE2, 6),
  };
  chars.PIO.userPaper = P.paper('RECURSO\nACEPTADO'); chars.MA.userCase = P.briefcase();
  const world = { ...W, sets, chars };
  return { ...world, shots: makeShots(world) };
});

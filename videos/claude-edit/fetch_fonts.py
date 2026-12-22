"""Downloads the two typefaces used in the edit (both SIL Open Font License) from the npm registry into fonts/."""
import io, os, tarfile, urllib.request
from fontTools.ttLib import TTFont
HERE = os.path.dirname(os.path.abspath(__file__)); os.makedirs(os.path.join(HERE, 'fonts'), exist_ok=True)
for name in ('anybody', 'newsreader'):
    url = f'https://registry.npmjs.org/@fontsource-variable/{name}/-/{name}-5.3.1.tgz'; tar = tarfile.open(fileobj=io.BytesIO(urllib.request.urlopen(url).read()))
    f = TTFont(io.BytesIO(tar.extractfile(f'package/files/{name}-latin-standard-normal.woff2').read())); f.flavor = None; f.save(os.path.join(HERE, 'fonts', f'{name}.ttf')); print(name, 'ok')

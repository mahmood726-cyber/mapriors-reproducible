"""PNG panels to verified 300 dpi RGB LZW TIFF; downscale only."""
from pathlib import Path
from PIL import Image
BASE = Path(__file__).resolve().parent

def convert(source, destination):
    with Image.open(source) as original:
        image = original.convert('RGB')
        if image.width > 3000:
            image = image.resize((3000, max(1, round(image.height * 3000 / image.width))), Image.Resampling.LANCZOS)
        image.save(destination, format='TIFF', compression='tiff_lzw', dpi=(300, 300))
    with Image.open(destination) as result:
        result.load()
        dpi = result.info.get('dpi', (0, 0))
        compression = result.info.get('compression')
        if result.mode != 'RGB' or compression != 'tiff_lzw' or min(dpi) < 300 or result.width > 3000:
            raise ValueError(f'TIFF verification failed: {destination}')
        return (destination.name, result.width, result.height, result.mode, compression, dpi)

def main():
    sources = [BASE / 'raw' / f'Figure1{panel}.png' for panel in 'AB']
    if any(not p.is_file() for p in sources):
        raise SystemExit('Missing captured Figure1A.png or Figure1B.png; no TIFFs written.')
    print('File\tWidth\tHeight\tMode\tCompression\tDPI')
    for source in sources:
        print('\t'.join(map(str, convert(source, BASE / (source.stem + '.tif')))))

if __name__ == '__main__':
    main()

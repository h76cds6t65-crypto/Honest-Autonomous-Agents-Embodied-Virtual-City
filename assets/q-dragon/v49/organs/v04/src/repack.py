"""Lossless compression for large Blender assets; verify the complete uncompressed byte stream."""
from pathlib import Path
import sys,hashlib,json,os
import zstandard as z
root=Path(__file__).resolve().parents[1]
def read(p):
    with p.open('rb') as fh,z.ZstdDecompressor().stream_reader(fh,read_across_frames=True) as f:return f.read()
def repack(p):
    dst=p.with_suffix('.packing');raw=read(p);assert raw.startswith(b'BLENDER')
    dst.write_bytes(z.ZstdCompressor(level=19,write_checksum=True).compress(raw));assert read(dst)==raw
    row=dict(before_bytes=p.stat().st_size,after_bytes=dst.stat().st_size,uncompressed_sha256=hashlib.sha256(raw).hexdigest())
    os.replace(dst,p);(root/'qa'/('compressed_'+p.stem+'.json')).write_text(json.dumps(row)+'\n')
if __name__=='__main__':
    for filename in sys.argv[1:]:repack(Path(filename))

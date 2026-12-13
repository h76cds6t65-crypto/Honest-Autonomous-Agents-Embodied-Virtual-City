"""Read container framing only. This does not load scenes or run scripts."""
import argparse, collections, gzip, io, json, struct, sys
from pathlib import Path

def inspect(raw):
    codec='none'
    if raw.startswith(b'\x28\xb5\x2f\xfd'):
        import zstandard
        codec='zstd'
        f=zstandard.ZstdDecompressor().stream_reader(io.BytesIO(raw))
    elif raw.startswith(b'\x1f\x8b'):
        codec='gzip'
        f=gzip.GzipFile(fileobj=io.BytesIO(raw))
    else:
        f=io.BytesIO(raw)
    def read(n):
        data=f.read(n)
        if len(data)!=n:
            raise ValueError('truncated stream')
        return data
    with f:
        hdr=read(12)
        if not hdr.startswith(b'BLENDER'):
            raise ValueError('unknown magic')
        if hdr[7:]==b'17-01':
            hdr+=read(5)
            if hdr[12:13]!=b'v' or not hdr[13:].isdigit():
                raise ValueError('unrecognized extended format')
            layout=struct.Struct('<4s4xQQII')
            len_index=2
        elif hdr[7] in b'-_' and hdr[8] in b'vV' and hdr[9:].isdigit():
            layout=struct.Struct(('<' if hdr[8]==118 else '>')+'4sI'+('Q' if hdr[7]==45 else 'I')+'II')
            len_index=1
        else:
            raise ValueError('unsupported header')
        codes=collections.Counter()
        offset=len(hdr)
        while True:
            fields=layout.unpack(read(layout.size))
            code=fields[0]
            n=fields[len_index]
            offset+=layout.size+n
            if offset>8*1024**3:
                raise ValueError('review expanded size')
            codes[code]+=1
            if code==b'ENDB':
                if n or f.read(1) or codes[b'DNA1']!=1:
                    raise ValueError('invalid trailer or DNA count')
                break
            if code==b'DNA1':
                if n<4 or read(4)!=b'SDNA':
                    raise ValueError('bad DNA marker')
                n-=4
            while n:
                take=min(n,2**20)
                read(take)
                n-=take
        return dict(header=hdr.decode('ascii'),compression=codec,blocks=sum(codes.values()),expanded=offset,
                    object_blocks=codes[b'OB\0\0'],library_blocks=codes[b'LI\0\0'])

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('files',nargs='+',type=Path)
    for filename in p.parse_args().files:
        print(json.dumps([str(filename),inspect(filename.read_bytes())]))

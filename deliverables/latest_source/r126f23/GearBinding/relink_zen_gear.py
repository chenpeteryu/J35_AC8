"""Precisely relink two gear imports without rewriting unrelated Zen imports."""
from pathlib import Path
from shutil import copytree
import struct
import sys

old, edited, out = map(Path, sys.argv[1:4])
copytree(old, out)
keys = ("36138ca52cadb97d00000001", "4e8c6e17d4640b4200000001")
changes = dict(zip(
    ("ecdbf95a4f0160e4", "90f16f43593eee59"),
    ("2ce6abd7bed0736b", "d2c72ba52310b415"),
))


def header(path):
    file, = (path / "chunks").glob("*06")
    return file, bytearray(file.read_bytes())


def package_rows(data, key):
    count, = struct.unpack_from("<I", data, 16)
    at = data.index(bytes.fromhex(key[:16]), 20, 20+count*8)
    assert (at-20)%8==0
    row = 24+count*8+16*((at-20)//8)
    number, offset = struct.unpack_from("<II", data, row)
    return list(range(row+offset, row+offset+8*number, 8))


def batch(data, at):
    count, size, version = struct.unpack_from("<IIQ", data, at)
    assert version == 0xC1640000
    limits = at+16+count*8
    start = limits+count*2
    cursor = start
    rows = []
    for index in range(count):
        length, = struct.unpack_from(">H", data, limits+index*2)
        assert length < 32768
        rows.append((data[cursor:cursor+length], data[at+16+index*8:at+24+index*8]))
        cursor += length
    assert cursor == start+size
    return rows, cursor


def encode(rows):
    return (struct.pack("<IIQ", len(rows), sum(len(name) for name,_ in rows), 0xC1640000)
            + b"".join(digest for _,digest in rows)
            + b"".join(struct.pack(">H",len(name)) for name,_ in rows)
            + b"".join(name for name,_ in rows))


head_file, head = header(out)
_, donor_head = header(edited)
for key in keys:
    file = out / "chunks" / key
    data = file.read_bytes()
    donor = (edited/"chunks"/key).read_bytes()
    summary = list(struct.unpack_from("<13I", data))
    target = struct.unpack_from("<13I", donor)
    assert summary[0] == target[0] == 0
    refs, ends = batch(data,summary[12])
    donor_refs, _ = batch(donor,target[12])
    old_rows = package_rows(head,key)
    donor_rows = package_rows(donor_head,key)
    assert len(refs)==len(old_rows) and len(donor_refs)==len(donor_rows)
    donor_by_id = {donor_head[at:at+8].hex(): i for i, at in enumerate(donor_rows)}
    public, imports, exports = summary[6:9]
    dp, di, de = target[6:9]
    indices = list(struct.unpack_from(f"<{(exports-imports)//8}Q",data,imports))
    incoming = list(struct.unpack_from(f"<{(de-di)//8}Q",donor,di))
    hashes = list(struct.unpack_from(f"<{(imports-public)//8}Q",data,public))
    names, end_names = batch(data,52)
    donor_names, _ = batch(donor,52)
    donor_name_map = dict(donor_names)
    replaced = set()
    for i, at in enumerate(old_rows):
        source = head[at:at+8].hex()
        if source not in changes:
            continue
        new = changes[source]
        new_i = donor_by_id[new]
        old_name = refs[i][0]
        refs[i] = donor_refs[new_i]
        head[at:at+8] = bytes.fromhex(new)
        for n, (name, _) in enumerate(names):
            candidates = {
                old_name: refs[i][0],
                b"ABP_PlayerPlane_PP0021_su57_LandingGear_C": b"ABP_J35_LandingGear_C",
                b"SK_J35_Gear": b"SK_J35_GearNative",
            }
            if name in candidates and candidates[name] in donor_name_map:
                value = candidates[name]
                names[n] = (value, donor_name_map[value])
        matches = 0
        for index, item in enumerate(indices):
            if item>>62 != 2 or ((item>>32)&0x3fffffff)!=i:
                continue
            old_hash = hashes[item&0xffffffff]
            hash_table = {
                "081b75dd4cb10ef7":"081b75dd4cb10ef7",
                "79e62e55f612ec17":"17753e4fcf93fc61",
                "f86650057fa56b15":"3bfc858b8d96e559",
            }
            new_hash = int.from_bytes(bytes.fromhex(hash_table[old_hash.to_bytes(8,"little").hex()]),"little")
            donor_hashes = {struct.unpack_from("<Q",donor,dp+8*(other&0xffffffff))[0]
                            for other in incoming if other>>62==2 and ((other>>32)&0x3fffffff)==new_i}
            assert new_hash in donor_hashes
            if new_hash not in hashes:
                hashes.append(new_hash)
            indices[index] = (item & ~0xffffffff) | hashes.index(new_hash)
            matches += 1
        assert matches > 0
        replaced.add(source)
    assert replaced == set(changes)
    name_data=encode(names)
    ref_data=encode(refs)
    hash_data=struct.pack(f"<{len(hashes)}Q",*hashes)
    index_data=struct.pack(f"<{len(indices)}Q",*indices)
    shift_names = len(name_data)-(end_names-52)
    shift_hashes = len(hash_data)-(imports-public)
    shift_refs = len(ref_data)-(ends-summary[12])
    summary[1] += shift_names+shift_hashes+shift_refs
    summary[6] += shift_names
    for offset in range(7,13):
        summary[offset] += shift_names+shift_hashes
    result=(struct.pack("<13I",*summary)+name_data+data[end_names:public]+hash_data
            +index_data+data[exports:struct.unpack_from("<I",data,48)[0]]
            +ref_data+data[ends:])
    assert result[summary[1]:] == data[struct.unpack_from("<I",data,4)[0]:]
    file.write_bytes(result)
head_file.write_bytes(head)



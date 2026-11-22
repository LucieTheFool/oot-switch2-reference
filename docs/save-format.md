# Save file format & key hashes

## Key hashes

MurmurHash3 x86_32, seed 0, over the UTF-8 bytes of the full key name, no terminator. Enum values: an Enum record holds murmur3(value name).

| Name | Hash |
|---|---|
| AttackByWeapon | 0xB58C29C3 |
| PlayerStatus.Life | 0x31AB5580 |
| IsGet.Item_Boomerang | 0x7F4CE38D |

Placed-object flags (Skulltulas, some heart pieces, chests) use 64-bit keys that are not a hash of a known name; they are listed raw in keys64. Some objects keep a second key for the other age (key xor 2, unverified).

## Finding the tables in a save

Little-endian. Header: magic 0x01020304 at 0x00, format version at 0x04, data-area start at 0x08. From 0x28 to the data area: 8-byte records {u32 key hash, u32 value}. A record with hash 0 starts a section; its value is the type id of the records that follow. The first section (Bool) has no separator. Inline types keep the value in the record (Bool: non-zero = true; Enum: murmur3 of the value name). Every other type stores an offset into the data area; offsets ascend and each value ends where the next begins.

Type ids: 0 Bool, 1 BoolArray, 2 Int, 3 IntArray, 4 Float, 5 FloatArray, 6 Enum, 7 EnumArray, 8 Vector2, 9 Vector2Array, 10 Vector3, 11 Vector3Array, 12 String16, 13 String16Array, 14 String32, 15 String32Array, 16 String64, 17 String64Array, 18 Binary, 19 BinaryArray, 20 UInt, 21 UIntArray, 22 Int64, 23 Int64Array, 24 UInt64, 25 UInt64Array, 26 WString16, 27 WString16Array, 28 WString32, 29 WString32Array, 30 WString64, 31 WString64Array, 32 Bool64bitKey.

- **String16_32_64**: fixed 16/32/64-byte NUL-padded text
- **WString**: UTF-16, 2 bytes per char (WString16 = 32 bytes)
- **Vector2_3**: 2 or 3 f32
- **Arrays**: u32 count, then the elements
- **BoolArray**: u32 bit count, then bits packed in u32 words (bit i = word i>>5, bit i&31)
- **Binary**: u32 size, then the bytes
- **Bool64bitKey**: one record; its offset points to an ascending list of u64 keys running to the end of the file. Only keys that are set are stored; offset 0 = none; a trailing 0 is padding.

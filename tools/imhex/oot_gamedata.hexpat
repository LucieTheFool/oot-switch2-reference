// ImHex pattern: OoT Switch 2 remake GameData save container (build 1.1.1).
// Covers progress.sav, option.sav, caption.sav, account.sav and fasttravel.sav ("FTVR").
// Own work, derived from docs/save-format.md and docs/gamedata-container-path.md.
// Confidence per field is in docs/imhex-pattern.md. Little endian throughout.
//
// Use: open a .sav in ImHex, load this pattern (or run it headless, see README.md).

#pragma description OoT Switch 2 GameData container / FTVR fast-travel header
#pragma endian little
#pragma pattern_limit 5000000
#pragma array_limit 1000000
#pragma eval_depth 64

#include <std/mem.pat>
#include <std/core.pat>

const u32 GAMEDATA_MAGIC = 0x01020304;
const u32 FTVR_MAGIC     = 0x52565446;   // bytes 'F','T','V','R'
const u32 RECORDS_START  = 0x28;         // first record after the 0x20 bool separator
const u32 TYPE_BOOL64    = 32;

enum TypeId : u32 {
    Bool = 0,  BoolArray = 1,
    Int = 2,   IntArray = 3,
    Float = 4, FloatArray = 5,
    Enum = 6,  EnumArray = 7,
    Vector2 = 8,  Vector2Array = 9,
    Vector3 = 10, Vector3Array = 11,
    String16 = 12, String16Array = 13,
    String32 = 14, String32Array = 15,
    String64 = 16, String64Array = 17,
    Binary = 18,   BinaryArray = 19,
    UInt = 20,     UIntArray = 21,
    Int64 = 22,    Int64Array = 23,
    UInt64 = 24,   UInt64Array = 25,
    WString16 = 26, WString16Array = 27,
    WString32 = 28, WString32Array = 29,
    WString64 = 30, WString64Array = 31,
    Bool64bitKey = 32
};

// ---- value layouts (stored in the data area, referenced by absolute file offset) ----
struct Vec2 { float x; float y; };
struct Vec3 { float x; float y; float z; };
struct Str<auto N>  { char    text[N]; } [[format("fmt_str")]];
struct WStr<auto N> { char16  text[N]; };
struct Blob { u32 size; u8 data[size]; };      // no padding between blobs
struct BitWords<auto Count> { u32 words[(Count + 31) / 32]; };   // bit i = word i>>5, bit i&31

fn fmt_str(auto s) { return s.text; };

// ---- records ----
// A section is `{0, type id}` followed by records `{hash, value-or-offset}`.
struct Record<auto T> {
    u32 hash;
    u32 raw;                               // inline value, or absolute offset, or 0
    match (T) {
        (TypeId::Bool):         { bool value @ addressof(raw); }   // 1 inline byte, 3 bytes unused
        (TypeId::Int):          { s32  value @ addressof(raw); }
        (TypeId::Float):        { float value @ addressof(raw); }
        (TypeId::Enum):         { u32  value @ addressof(raw); }   // enum member hash
        (TypeId::UInt):         { u32  value @ addressof(raw); }

        (TypeId::BoolArray):    { u32 count @ raw; BitWords<count> bits @ raw + 4; }
        (TypeId::IntArray):     { u32 count @ raw; s32   v[count] @ raw + 4; }
        (TypeId::FloatArray):   { u32 count @ raw; float v[count] @ raw + 4; }
        (TypeId::EnumArray):    { u32 count @ raw; u32   v[count] @ raw + 4; }
        (TypeId::UIntArray):    { u32 count @ raw; u32   v[count] @ raw + 4; }

        (TypeId::Vector2):      { Vec2 value @ raw; }
        (TypeId::Vector2Array): { u32 count @ raw; Vec2 v[count] @ raw + 4; }
        (TypeId::Vector3):      { Vec3 value @ raw; }
        (TypeId::Vector3Array): { u32 count @ raw; Vec3 v[count] @ raw + 4; }

        (TypeId::String16):      { Str<16> value @ raw; }
        (TypeId::String16Array): { u32 count @ raw; Str<16> v[count] @ raw + 4; }
        (TypeId::String32):      { Str<32> value @ raw; }
        (TypeId::String32Array): { u32 count @ raw; Str<32> v[count] @ raw + 4; }
        (TypeId::String64):      { Str<64> value @ raw; }
        (TypeId::String64Array): { u32 count @ raw; Str<64> v[count] @ raw + 4; }

        (TypeId::WString16):      { WStr<16> value @ raw; }
        (TypeId::WString16Array): { u32 count @ raw; WStr<16> v[count] @ raw + 4; }
        (TypeId::WString32):      { WStr<32> value @ raw; }
        (TypeId::WString32Array): { u32 count @ raw; WStr<32> v[count] @ raw + 4; }
        (TypeId::WString64):      { WStr<64> value @ raw; }
        (TypeId::WString64Array): { u32 count @ raw; WStr<64> v[count] @ raw + 4; }

        (TypeId::Binary):       { Blob value @ raw; }
        (TypeId::BinaryArray):  { u32 count @ raw; Blob v[count] @ raw + 4; }

        (TypeId::Int64):        { s64 value @ raw; }
        (TypeId::Int64Array):   { u32 count @ raw; s64 v[count] @ raw + 4; }
        (TypeId::UInt64):       { u64 value @ raw; }
        (TypeId::UInt64Array):  { u32 count @ raw; u64 v[count] @ raw + 4; }

        (TypeId::Bool64bitKey): {
            // hash is the file-kind hash; raw is the list offset, 0 = no list.
            // List: ascending non-zero u64 keys, then one u64 0, running to end of file.
            if (raw != 0) {
                u64 keys[while(std::mem::read_unsigned($, 8) != 0)] @ raw;
                u64 terminator @ raw + sizeof(keys);
            }
        }
        (_): {}   // unknown type id: game skips to next separator
    }
};

struct Section {
    u32 separator;                // always 0
    TypeId type;
    // Records run until the next zero hash or the data area start.
    Record<type> records[while($ < parent.data_start && std::mem::read_unsigned($, 4) != 0)];
};

// ---- containers ----
struct GameData {
    u32 magic;                    // 0x01020304
    u32 version;                  // init parameter of the writer; not compared by the parser
    u32 data_start;               // = SaveDataOffsetPos = 0x28 + 8*(records+32)
    u8  zero_0C[0x14];            // 0x0C..0x1F
    // Section 0 (Bool) separator sits at 0x20 as {0,0}: Section handles it uniformly.
    Section sections[while($ < data_start)];
};

// fasttravel.sav: fixed 1,024 bytes. Not a GameData container.
struct FastTravel {
    char magic[4];                // 'FTVR'
    u32  version;                 // 1 in all samples
    u32  count;                   // 0 or 2 in samples (guess: number of u32 entries)
    u32  entries[count];          // guess; samples carry 8 non-zero bytes for count 2
    u8   rest[1024 - $];          // zero in all samples
};

// The first word picks the layout; file size does not matter.
struct SaveFile {
    u32 first_word @ 0x00 [[hidden]];
    if (first_word == GAMEDATA_MAGIC) {
        GameData gamedata @ 0x00;
    } else if (first_word == FTVR_MAGIC) {
        FastTravel fasttravel @ 0x00;
    } else {
        std::error("Not a GameData container (0x01020304) or FTVR file");
    }
};

SaveFile save @ 0x00;

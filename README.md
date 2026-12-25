# zstd

Zstandard compression for Foundation programs. Its files are those of the `zstd` program, and it is written in Foundation
alone.

- `Compress` makes a frame with the size and a checksum of the data. `Fast`, `Good` and `Best` tell how much work it does.
- `Decompress` reads frames of any kind, also several in a row, and finds damage from the checksums. It never returns more
  bytes than the limit it is given, whatever the data says.
- `ReadDictionary` reads a dictionary that `zstd --train` made. `CompressWith` and `DecompressWith` use one. Small texts
  that are alike, such as rows or messages, get much smaller with it.

`Good` makes files about as small as `zstd -9`, and `Best` a little smaller ones. The package packs some 10 megabytes in a
second and unpacks some 70, much less than the C library does. Everything is held in memory.

## Use

```
dependency octets ^0.1.0 registry foundation
dependency zstd ^0.1.0 registry foundation
```

```foundation
import octets
import zstd

fn saved(note String) octets.Octets {
    zstd.Compress(octets.FromText(note), .Good)
}

fn loaded(file octets.Octets) Result<String, String> {
    const data = zstd.Decompress(file, 16777216) else reason {
        return .Err(reason)
    }
    const note = data.Text() else {
        return .Err("the note is not text")
    }
    .Ok(note)
}
```

The tests read 102 files that the `zstd` program made with many options and a dictionary, pack data of many shapes and read
it back, and turn every bit of a file. `gen/main.py` makes the files.

## License

MIT OR Apache-2.0.

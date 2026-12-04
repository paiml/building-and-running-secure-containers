# /// script
# requires-python = ">=3.13"
# dependencies = []
# ///
"""Looks through every layer of a saved image for paths that contain a word.

    docker save notes-service -o notes.tar
    uv run layers.py notes.tar secrets

For each layer that adds or deletes a matching path, it prints the step that made the
layer, what the layer adds or deletes, and the first line of each small file it adds.
"""
import json
import sys
import tarfile

WHITEOUT = ".wh."  # how a layer marks a file deleted from the layers below it


def layers(image):
    """Each layer's build step and its tar file, from the bottom of the image up."""
    manifest = json.load(image.extractfile("manifest.json"))[0]
    config = json.load(image.extractfile(manifest["Config"]))
    steps = [h.get("created_by", "") for h in config["history"] if not h.get("empty_layer")]
    for step, path in zip(steps, manifest["Layers"]):
        yield step, tarfile.open(fileobj=image.extractfile(path), mode="r:*")


def matches(layer, word):
    for member in layer.getmembers():
        folder, _, name = member.name.rpartition("/")
        if name.startswith(WHITEOUT):
            deleted = f"{folder}/{name[len(WHITEOUT):]}".lstrip("/")
            if word in deleted:
                yield f"  deletes {deleted}"
        elif word in member.name:
            yield f"  adds    {member.name}"
            if member.isfile() and member.size < 200:
                first = layer.extractfile(member).read().decode(errors="replace").splitlines()[:1]
                yield f"          {first[0] if first else ''}"


def main(saved, word):
    found = 0
    with tarfile.open(saved) as image:
        for number, (step, layer) in enumerate(layers(image), 1):
            lines = list(matches(layer, word))
            if lines:
                found += 1
                print(f"layer {number}: {step.removesuffix(' # buildkit')[:60]}")
                print("\n".join(lines))
    if not found:
        print(f"no layer adds or deletes anything named {word}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("usage: layers.py <saved image .tar> <word>")
    main(sys.argv[1], sys.argv[2])

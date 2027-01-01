export async function readUpload(file: File) {
  if (file.size > 250000) throw Error("Use a file under 250 KB.");
  // Ignore the BOM as a decoder instruction so it survives as a character.
  const decoder = new TextDecoder("utf-8", { fatal: true, ignoreBOM: true });
  return { name: file.name, text: decoder.decode(await file.arrayBuffer()) };
}

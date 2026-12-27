const p = new URLSearchParams(location.search);
history.replaceState(null, "", location.pathname);
const channel = new BroadcastChannel(
  "research-" + location.pathname.split("/").pop(),
);
channel.postMessage({
  code:
    !p.has("error") &&
    p.getAll("code").length === 1 &&
    p.getAll("state").length === 1
      ? p.get("code")
      : null,
  state: p.get("state"),
});
channel.close();
window.close();

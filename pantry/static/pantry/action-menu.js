document.addEventListener("click", (event) => {
  const trigger = event.target.closest("[popovertarget]");
  if (!trigger) return;

  const menu = document.getElementById(trigger.getAttribute("popovertarget"));
  if (!menu) return;

  requestAnimationFrame(() => {
    if (!menu.matches(":popover-open")) return;

    const triggerBounds = trigger.getBoundingClientRect();
    const menuBounds = menu.getBoundingClientRect();
    const edge = 8;
    const gap = 6;
    const left = Math.max(
      edge,
      Math.min(
        triggerBounds.right - menuBounds.width,
        window.innerWidth - menuBounds.width - edge,
      ),
    );
    const below = triggerBounds.bottom + gap;
    const top =
      below + menuBounds.height <= window.innerHeight - edge
        ? below
        : Math.max(edge, triggerBounds.top - menuBounds.height - gap);

    menu.style.left = `${left}px`;
    menu.style.top = `${top}px`;
  });
});

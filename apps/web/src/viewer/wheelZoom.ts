type Point = { x: number; y: number };

export function wheelZoomDelta(event: WheelEvent, viewerHeight: number): number {
  const unit = event.deltaMode === 1 ? 16 : event.deltaMode === 2 ? viewerHeight : 1;
  return Math.max(-180, Math.min(180, event.deltaY * unit));
}

export function zoomAnchor(surface: HTMLElement, point: Point) {
  const before = surface.getBoundingClientRect();
  if (!before.width || !before.height) return;
  const fraction = (value: number) => Math.min(1, Math.max(0, value));
  const x = fraction((point.x - before.left) / before.width);
  const y = fraction((point.y - before.top) / before.height);
  const previousX = before.left + x * before.width;
  const previousY = before.top + y * before.height;
  return (viewer: HTMLElement) => {
    if (!viewer.contains(surface)) return;
    const after = surface.getBoundingClientRect();
    viewer.scrollLeft += after.left + x * after.width - previousX;
    viewer.scrollTop += after.top + y * after.height - previousY;
  };
}

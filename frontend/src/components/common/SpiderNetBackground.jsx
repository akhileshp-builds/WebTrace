import React, { useEffect, useRef } from 'react';

const MAX_EDGE_DIST = 150;
const SPOTLIGHT_RADIUS = 250;
const CURSOR_THREAD_RADIUS = 160;
const DRIFT_SPEED = 0.15;

function getNodeCountForWidth(width) {
  if (width < 640) return 65;
  if (width < 1280) return 78;
  return 90;
}

function createNodes(width, height, count) {
  const nodes = [];
  for (let i = 0; i < count; i += 1) {
    const angle = Math.random() * Math.PI * 2;
    const speed = (0.4 + Math.random() * 0.6) * DRIFT_SPEED;
    nodes.push({
      x: Math.random() * width,
      y: Math.random() * height,
      vx: Math.cos(angle) * speed,
      vy: Math.sin(angle) * speed,
      radius: 1.5,
    });
  }
  return nodes;
}

export default function SpiderNetBackground() {
  const canvasRef = useRef(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return undefined;
    const ctx = canvas.getContext('2d');
    if (!ctx) return undefined;

    let width = window.innerWidth;
    let height = window.innerHeight;
    let dpr = Math.min(window.devicePixelRatio || 1, 2);
    let nodes = createNodes(width, height, getNodeCountForWidth(width));

    const pointer = {
      targetX: -9999,
      targetY: -9999,
      x: -9999,
      y: -9999,
      active: false,
      alpha: 0,
    };

    const resizeCanvas = () => {
      width = window.innerWidth;
      height = window.innerHeight;
      dpr = Math.min(window.devicePixelRatio || 1, 2);
      canvas.width = Math.floor(width * dpr);
      canvas.height = Math.floor(height * dpr);
      canvas.style.width = `${width}px`;
      canvas.style.height = `${height}px`;
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

      const desiredCount = getNodeCountForWidth(width);
      if (nodes.length !== desiredCount) {
        nodes = createNodes(width, height, desiredCount);
      }
    };

    resizeCanvas();

    let resizeTimer = null;
    const handleResize = () => {
      if (resizeTimer) clearTimeout(resizeTimer);
      resizeTimer = setTimeout(resizeCanvas, 150);
    };

    const handleMouseMove = (e) => {
      pointer.targetX = e.clientX;
      pointer.targetY = e.clientY;
      if (!pointer.active) {
        pointer.x = e.clientX;
        pointer.y = e.clientY;
      }
      pointer.active = true;
    };

    const handleMouseLeave = () => {
      pointer.active = false;
    };

    window.addEventListener('resize', handleResize);
    window.addEventListener('mousemove', handleMouseMove, { passive: true });
    document.addEventListener('mouseleave', handleMouseLeave);
    window.addEventListener('blur', handleMouseLeave);

    let rafId = null;

    const render = () => {
      ctx.clearRect(0, 0, width, height);

      // Smooth spotlight fade & cursor interpolation
      const targetAlpha = pointer.active ? 1 : 0;
      pointer.alpha += (targetAlpha - pointer.alpha) * 0.08;
      if (pointer.active) {
        pointer.x += (pointer.targetX - pointer.x) * 0.22;
        pointer.y += (pointer.targetY - pointer.y) * 0.22;
      }

      // 1. Update node positions with meditative drift
      for (let i = 0; i < nodes.length; i += 1) {
        const n = nodes[i];
        n.x += n.vx;
        n.y += n.vy;

        if (n.x < -10) n.x = width + 10;
        else if (n.x > width + 10) n.x = -10;

        if (n.y < -10) n.y = height + 10;
        else if (n.y > height + 10) n.y = -10;
      }

      // 2. Draw edges (Stealth hairline + Hover-only Signal Orange spotlight)
      const maxDistSq = MAX_EDGE_DIST * MAX_EDGE_DIST;
      const spotlightSq = SPOTLIGHT_RADIUS * SPOTLIGHT_RADIUS;
      const hasSpotlight = pointer.alpha > 0.01;

      for (let i = 0; i < nodes.length; i += 1) {
        const a = nodes[i];
        for (let j = i + 1; j < nodes.length; j += 1) {
          const b = nodes[j];
          const dx = b.x - a.x;
          const dy = b.y - a.y;
          const distSq = dx * dx + dy * dy;

          if (distSq > maxDistSq) continue;

          const dist = Math.sqrt(distSq);
          const edgeFactor = 1 - dist / MAX_EDGE_DIST;

          // Base stealth hairline
          ctx.beginPath();
          ctx.moveTo(a.x, a.y);
          ctx.lineTo(b.x, b.y);
          ctx.strokeStyle = `rgba(255, 255, 255, ${(0.04 * edgeFactor).toFixed(4)})`;
          ctx.lineWidth = 0.75;
          ctx.stroke();

          // Signal Orange illumination within cursor spotlight
          if (hasSpotlight) {
            const mx = (a.x + b.x) * 0.5;
            const my = (a.y + b.y) * 0.5;
            const cdx = mx - pointer.x;
            const cdy = my - pointer.y;
            const cDistSq = cdx * cdx + cdy * cdy;

            if (cDistSq < spotlightSq) {
              const cDist = Math.sqrt(cDistSq);
              const falloff = Math.pow(1 - cDist / SPOTLIGHT_RADIUS, 1.5);
              const orangeAlpha = 0.65 * falloff * edgeFactor * pointer.alpha;
              if (orangeAlpha > 0.01) {
                ctx.beginPath();
                ctx.moveTo(a.x, a.y);
                ctx.lineTo(b.x, b.y);
                ctx.strokeStyle = `rgba(255, 85, 0, ${orangeAlpha.toFixed(4)})`;
                ctx.lineWidth = 0.9;
                ctx.stroke();
              }
            }
          }
        }
      }

      // 3. Draw dynamic temporary silk threads from cursor to nearby nodes + illuminate nodes
      const threadSq = CURSOR_THREAD_RADIUS * CURSOR_THREAD_RADIUS;

      for (let i = 0; i < nodes.length; i += 1) {
        const n = nodes[i];

        // Stealth default node
        ctx.beginPath();
        ctx.arc(n.x, n.y, n.radius, 0, Math.PI * 2);
        ctx.fillStyle = '#1F1F24';
        ctx.fill();

        if (hasSpotlight) {
          const dx = n.x - pointer.x;
          const dy = n.y - pointer.y;
          const distSq = dx * dx + dy * dy;

          // Dynamic cursor-to-node silk thread
          if (distSq < threadSq) {
            const dist = Math.sqrt(distSq);
            const threadAlpha = (1 - dist / CURSOR_THREAD_RADIUS) * 0.55 * pointer.alpha;
            if (threadAlpha > 0.01) {
              ctx.beginPath();
              ctx.moveTo(pointer.x, pointer.y);
              ctx.lineTo(n.x, n.y);
              ctx.strokeStyle = `rgba(255, 85, 0, ${threadAlpha.toFixed(4)})`;
              ctx.lineWidth = 0.85;
              ctx.stroke();
            }
          }

          // Spotlight node highlight
          if (distSq < spotlightSq) {
            const dist = Math.sqrt(distSq);
            const falloff = Math.pow(1 - dist / SPOTLIGHT_RADIUS, 1.4);
            const nodeAlpha = 0.85 * falloff * pointer.alpha;

            ctx.beginPath();
            ctx.arc(n.x, n.y, n.radius + falloff * 1.1, 0, Math.PI * 2);
            ctx.fillStyle = `rgba(255, 85, 0, ${nodeAlpha.toFixed(4)})`;
            ctx.fill();

            if (dist < 90) {
              ctx.beginPath();
              ctx.arc(n.x, n.y, 0.9, 0, Math.PI * 2);
              ctx.fillStyle = `rgba(255, 255, 255, ${(0.75 * pointer.alpha).toFixed(4)})`;
              ctx.fill();
            }
          }
        }
      }

      rafId = requestAnimationFrame(render);
    };

    rafId = requestAnimationFrame(render);

    return () => {
      if (rafId) cancelAnimationFrame(rafId);
      if (resizeTimer) clearTimeout(resizeTimer);
      window.removeEventListener('resize', handleResize);
      window.removeEventListener('mousemove', handleMouseMove);
      document.removeEventListener('mouseleave', handleMouseLeave);
      window.removeEventListener('blur', handleMouseLeave);
    };
  }, []);

  return (
    <canvas
      ref={canvasRef}
      aria-hidden="true"
      className="fixed inset-0 z-0 pointer-events-none"
    />
  );
}

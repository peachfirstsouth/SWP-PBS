import { useMemo } from 'react';
import styles from './PayosQrPreview.module.css';

interface PayosQrPreviewProps {
  orderCode: number;
  amount: number;
  qrCode?: string | null;
  checkoutUrl?: string | null;
  compact?: boolean;
}

const GRID = 25;

function isFinderCell(r: number, c: number): boolean | null {
  const corners: [number, number][] = [
    [0, 0],
    [0, GRID - 7],
    [GRID - 7, 0],
  ];
  for (const [sr, sc] of corners) {
    if (r >= sr && r < sr + 7 && c >= sc && c < sc + 7) {
      const dr = r - sr;
      const dc = c - sc;
      if (dr === 0 || dr === 6 || dc === 0 || dc === 6) return true;
      if (dr >= 2 && dr <= 4 && dc >= 2 && dc <= 4) return true;
      return false;
    }
    // 1-cell quiet separator around finder pattern
    if (r >= sr - 1 && r <= sr + 7 && c >= sc - 1 && c <= sc + 7) return false;
  }
  // Small alignment square near bottom-right
  if (r >= GRID - 9 && r <= GRID - 5 && c >= GRID - 9 && c <= GRID - 5) {
    const dr = r - (GRID - 9);
    const dc = c - (GRID - 9);
    if (dr === 0 || dr === 4 || dc === 0 || dc === 4 || (dr === 2 && dc === 2)) return true;
    return false;
  }
  return null;
}

function buildMatrix(seedText: string): Array<{ x: number; y: number }> {
  let h = 2166136261;
  for (let i = 0; i < seedText.length; i++) {
    h ^= seedText.charCodeAt(i);
    h = Math.imul(h, 16777619);
  }
  const cells: Array<{ x: number; y: number }> = [];
  for (let r = 0; r < GRID; r++) {
    for (let c = 0; c < GRID; c++) {
      const fixed = isFinderCell(r, c);
      let dark: boolean;
      if (fixed !== null) {
        dark = fixed;
      } else if (r === 6 || c === 6) {
        dark = (r + c) % 2 === 0;
      } else {
        h ^= (r * 31 + c * 17) & 0xff;
        h = Math.imul(h, 16777619);
        dark = ((h >>> 24) & 1) === 1;
      }
      if (dark) cells.push({ x: c, y: r });
    }
  }
  return cells;
}

export function PayosQrPreview({ orderCode, amount, qrCode, checkoutUrl, compact }: PayosQrPreviewProps) {
  const seed = `${orderCode}|${amount}|${qrCode ?? ''}`;
  const cells = useMemo(() => buildMatrix(seed), [seed]);

  return (
    <div className={styles.wrap}>
      <span className={styles.badge}>VietQR · PayOS</span>
      <div className={styles.qrFrame}>
        <svg
          className={compact ? styles.qrSvgCompact : styles.qrSvg}
          viewBox={`0 0 ${GRID} ${GRID}`}
          shapeRendering="crispEdges"
          role="img"
          aria-label={`Mã QR PayOS đơn ${orderCode}`}
        >
          <rect width={GRID} height={GRID} fill="#ffffff" />
          {cells.map((cell) => (
            <rect key={`${cell.x}-${cell.y}`} x={cell.x} y={cell.y} width="1" height="1" fill="#111111" />
          ))}
        </svg>
      </div>
      <div className={styles.info}>
        <span className={styles.amount}>{amount.toLocaleString('vi-VN')}₫</span>
        <span>Mã đơn PayOS: <code>{orderCode}</code></span>
        {checkoutUrl && (
          <a className={styles.link} href={checkoutUrl} target="_blank" rel="noreferrer">
            Mở trang thanh toán PayOS
          </a>
        )}
      </div>
    </div>
  );
}

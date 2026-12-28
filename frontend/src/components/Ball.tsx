interface BallProps {
  n: number;
  variant?: 'default' | 'virada' | 'neutral';
  size?: 'md' | 'sm';
}

export function Ball({ n, variant = 'default', size = 'md' }: BallProps) {
  const cls = ['ball', variant === 'default' ? '' : variant, size === 'sm' ? 'sm' : ''].filter(Boolean).join(' ');
  return <span className={cls}>{String(n).padStart(2, '0')}</span>;
}

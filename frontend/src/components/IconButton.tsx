import type { ButtonHTMLAttributes, ReactNode } from 'react';

interface IconButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  label: string;
  active?: boolean;
  children: ReactNode;
}

export function IconButton({
  label,
  active = false,
  children,
  className = '',
  ...props
}: IconButtonProps) {
  return (
    <button
      type="button"
      title={label}
      aria-label={label}
      className={[
        'inline-flex items-center justify-center rounded-sm p-1.5 transition-all duration-150 active:scale-95',
        active
          ? 'text-light-primary dark:text-dark-on-surface bg-light-surface-panel dark:bg-dark-active'
          : 'text-light-secondary-text dark:text-dark-secondary-text hover:text-light-on-surface dark:hover:text-dark-on-surface hover:bg-light-surface-panel/70 dark:hover:bg-dark-hover',
        className,
      ].join(' ')}
      {...props}
    >
      {children}
    </button>
  );
}

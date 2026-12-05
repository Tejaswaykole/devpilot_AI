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
        'inline-flex items-center justify-center rounded-sm p-1.5 transition-colors duration-150',
        active
          ? 'text-light-primary dark:text-dark-primary bg-light-surface-panel dark:bg-dark-surface-elevated'
          : 'text-light-secondary-text dark:text-dark-secondary-text hover:text-light-on-surface dark:hover:text-dark-on-surface hover:bg-light-surface-panel/70 dark:hover:bg-dark-surface-elevated/70',
        className,
      ].join(' ')}
      {...props}
    >
      {children}
    </button>
  );
}

import type { LanguageConfig } from '@/types/workspace';

export const LANGUAGE_REGISTRY: LanguageConfig[] = [
  {
    id: 'python',
    displayName: 'Python',
    extensions: ['.py'],
    monacoLanguage: 'python',
    iconColorClass: 'text-[#3572A5]',
    enabled: true,
  },
  {
    id: 'html',
    displayName: 'HTML',
    extensions: ['.html', '.htm'],
    monacoLanguage: 'html',
    iconColorClass: 'text-[#E34C26]',
    enabled: true,
  },
  {
    id: 'css',
    displayName: 'CSS',
    extensions: ['.css'],
    monacoLanguage: 'css',
    iconColorClass: 'text-[#563D7C]',
    enabled: true,
  },
  {
    id: 'javascript',
    displayName: 'JavaScript',
    extensions: ['.js', '.mjs', '.cjs', '.jsx'],
    monacoLanguage: 'javascript',
    iconColorClass: 'text-[#F1E05A]',
    enabled: true,
  },
  {
    id: 'typescript',
    displayName: 'TypeScript',
    extensions: ['.ts', '.tsx'],
    monacoLanguage: 'typescript',
    iconColorClass: 'text-[#3178C6]',
    enabled: true,
  },
  // Extensible future language entries (A2+ ready)
  {
    id: 'java',
    displayName: 'Java',
    extensions: ['.java'],
    monacoLanguage: 'java',
    iconColorClass: 'text-[#B07219]',
    enabled: false,
  },
  {
    id: 'c',
    displayName: 'C',
    extensions: ['.c', '.h'],
    monacoLanguage: 'c',
    iconColorClass: 'text-[#555555]',
    enabled: false,
  },
  {
    id: 'cpp',
    displayName: 'C++',
    extensions: ['.cpp', '.hpp', '.cc'],
    monacoLanguage: 'cpp',
    iconColorClass: 'text-[#F34B7D]',
    enabled: false,
  },
  {
    id: 'go',
    displayName: 'Go',
    extensions: ['.go'],
    monacoLanguage: 'go',
    iconColorClass: 'text-[#00ADD8]',
    enabled: false,
  },
  {
    id: 'rust',
    displayName: 'Rust',
    extensions: ['.rs'],
    monacoLanguage: 'rust',
    iconColorClass: 'text-[#DEA584]',
    enabled: false,
  },
  {
    id: 'php',
    displayName: 'PHP',
    extensions: ['.php'],
    monacoLanguage: 'php',
    iconColorClass: 'text-[#4F5D95]',
    enabled: false,
  },
];

export function detectLanguageByFilename(filename: string): LanguageConfig | null {
  const lower = filename.toLowerCase();
  const dotIdx = lower.lastIndexOf('.');
  if (dotIdx === -1) return null;
  const ext = lower.slice(dotIdx);
  return LANGUAGE_REGISTRY.find((lang) => lang.extensions.includes(ext)) ?? null;
}

export function getMonacoLanguage(filename: string): string {
  return detectLanguageByFilename(filename)?.monacoLanguage ?? 'plaintext';
}

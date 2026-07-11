import styles from './LimitationsList.module.css';

export function LimitationsList({ limitations }: { limitations: string[] }) {
  if (limitations.length === 0) return null;
  return (
    <ul className={styles.list}>
      {limitations.map((item) => (
        <li key={item} className={styles.item}>
          {item}
        </li>
      ))}
    </ul>
  );
}

// A list of sources: DOIs link to the paper; anything without a DOI is labelled.
export default function Sources({ list }: { list: any[] }) {
  return (
    <ul className="sources">
      {list.map((s, i) => (
        <li key={i}>
          {s.authors ? `${s.authors} ` : ''}({s.year}). <i>{s.title}</i>.{' '}
          {s.doi ? <a href={`https://doi.org/${s.doi}`} target="_blank" rel="noreferrer">doi:{s.doi}</a>
            : <><a href={s.url} target="_blank" rel="noreferrer">link</a> <span className="muted">(not peer reviewed)</span></>}
        </li>
      ))}
    </ul>
  );
}

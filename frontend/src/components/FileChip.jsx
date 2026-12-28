import Icon from "./Icons.jsx";

const ICON = { image: "image", link: "link", document: "file" };

export default function FileChip({ file, onRemove }) {
  return (
    <span className="chip" title={file.name}>
      <Icon name={ICON[file.kind] || "file"} size={15} />
      <span>{file.name}</span>
      {onRemove && (
        <button type="button" aria-label={`Remove ${file.name}`} onClick={onRemove}><Icon name="close" size={13} /></button>
      )}
    </span>
  );
}

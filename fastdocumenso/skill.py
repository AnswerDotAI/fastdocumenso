"""Send documents for e-signature via the Documenso v2 API. Envelope, recipient, field, and audit operations are exposed as async functions.

Preconfigured async client `documenso` (needs `$DOCUMENSO_API_KEY`); await all calls. Under `safepyrun`, only allowlisted calls run; without it nothing is enforced — never call delete, cancel, or update operations.

# Allowed operations (`documenso.envelope`)

- `envelope_create`, `envelope_get`, `envelope_find`, `envelope_item_create_many`, `envelope_recipient_create_many`, `envelope_field_create_many`, `envelope_distribute`, `envelope_item_download`, `envelope_audit_log_find`

# Signing workflow

Inline setup (recipients and fields in `payload`, 2 calls):

```python
env = await documenso.envelope.envelope_create(                    # -> {'id': 'envelope_xxx'}
    payload={'title': 'NDA', 'type': 'DOCUMENT',
             'delegatedDocumentOwner': 'user@co.com',              # optional
             'recipients': [{'email': 'a@b.com', 'name': 'A', 'role': 'SIGNER',
                             'fields': [{'type': 'SIGNATURE', 'page': 1, 'positionX': 60,
                                         'positionY': 80, 'width': 25, 'height': 5}]}]},
    files=('doc.pdf', pdf_bytes, 'application/pdf'))               # tuple, Path, or list of them
eid = env['id']
res = await documenso.envelope.envelope_distribute(envelope_id=eid)  # sends real emails
# -> {'success': True, 'id': 'envelope_xxx', 'recipients': [{'id','name','email','token','role','signingOrder','signingUrl'}]}
signing_url = res['recipients'][0]['signingUrl']                   # https://app.documenso.com/sign/{token}
```

Existing envelope (add files, recipients, or fields step by step; `envelope_get` is the sole source of `envelopeItems[i]['id']`):

```python
await documenso.envelope.envelope_item_create_many(payload={'envelopeId': eid}, files=[path1, path2])
d = await documenso.envelope.envelope_get(envelope_id=eid)         # status, title, recipients, fields, envelopeItems, secondaryId, team, user, timestamps
item_id = d['envelopeItems'][0]['id']                              # 'envelope_item_xxx'

r = await documenso.envelope.envelope_recipient_create_many(       # -> {'data': [{...}]}
    envelope_id=eid, data=[{'email': 'a@b.com', 'name': 'A', 'role': 'SIGNER'}])
rid = r['data'][0]['id']                                           # int, e.g. 3171028

await documenso.envelope.envelope_field_create_many(               # -> {'data': [{...}]}
    envelope_id=eid,
    data=[{'recipientId': rid, 'envelopeItemId': item_id, 'type': 'SIGNATURE',
           'page': 1, 'positionX': 60, 'positionY': 80, 'width': 25, 'height': 5}])
```

# Querying, status, audit logs, download

```python
found = await documenso.envelope.envelope_find(status='PENDING', per_page=100,
    order_by_column='createdAt', order_by_direction='desc')        # paginated
d = await documenso.envelope.envelope_get(envelope_id=found['data'][0]['id'])
[(r['name'], r['signingStatus']) for r in d['recipients']]         # SIGNED | NOT_SIGNED
logs = await documenso.envelope.envelope_audit_log_find(envelope_id=eid, per_page=100)  # paginated
[(l['createdAt'], l['type'], l['data'].get('recipientName')) for l in logs['data']]
signed = await documenso.envelope.envelope_item_download(envelope_item_id=item_id)      # bytes; version='original'|'signed'|'pending' (default 'signed')
```

- paginated return (`envelope_find`, `envelope_audit_log_find`): `{'data': [...], 'count': int, 'currentPage': int, 'perPage': int, 'totalPages': int}`
- `envelope_find` filters: `query`, `status`, `type` (`DOCUMENT`/`TEMPLATE`), `source`, `folder_id`, `template_id`, `has_expired_recipients`; no date filter — sort by `createdAt` desc and slice client-side
- dashboard URL: `https://app.documenso.com/t/{d['team']['url']}/documents/{d['secondaryId'].split('_')[1]}`
- audit log entries: types include `EMAIL_SENT` (`data['isResending']` marks a reminder), `DOCUMENT_OPENED`, `DOCUMENT_RECIPIENT_COMPLETED`; `l['email']` is the actor (often the sender), recipient is in `l['data']`

# Constraints and gotchas

- `envelope_distribute`: sends real emails immediately; no `status` key in return; capture result in its own cell before inspecting    /cell error discards variables while the network call already went through
- `envelope_create`: returns `{'id': ...}` only; call `envelope_get` for item ids, recipients, fields, status, `team['url']`
- `delegatedDocumentOwner`: before `envelope_create`, ask for the user's Documenso account email (unless already known) to delegate ownership; requires team membership and *Delegate Document Ownership* in team settings, else silently ignored; if omitted, the API key's account owns the envelope
- multipart uploads (`envelope_create`, `envelope_item_create_many`): `payload` is a plain dict (JSON-encoded by client); `files` takes a `(filename, bytes, mimetype)` tuple, `Path`, or a list of them; for inline fields on multi-file envelopes, set `identifier` to the 0-based file index or exact filename
- field coordinates (`positionX`, `positionY`, `width`, `height`): page percentages, origin top-left
- `signingOrder`: cosmetic; all recipients are emailed at distribute time; check audit logs for opens and completions
- unannotated returns: print the whole dict rather than guessing keys
- id schemes: envelope/item ids are opaque strings (`envelope_xxx`, `envelope_item_xxx`); recipient/field ids are ints; `secondaryId` is the legacy numeric document id
- enums: statuses `DRAFT`/`PENDING`/`COMPLETED`/`REJECTED`/`CANCELLED`; roles `SIGNER`/`CC`/`VIEWER`/`APPROVER`/`ASSISTANT`; field types `SIGNATURE`/`FREE_SIGNATURE`/`INITIALS`/`NAME`/`EMAIL`/`DATE`/`TEXT`/`NUMBER`/`RADIO`/`CHECKBOX`/`DROPDOWN`"""
from pyskills.core import allow
from fastdocumenso.core import documenso_client

__all__ = ['documenso']

documenso = documenso_client()

allow(documenso.envelope.envelope_create,
      documenso.envelope.envelope_get,
      documenso.envelope.envelope_find,
      documenso.envelope.envelope_item_create_many,
      documenso.envelope.envelope_recipient_create_many,
      documenso.envelope.envelope_field_create_many,
      documenso.envelope.envelope_distribute,
      documenso.envelope.envelope_item_download,
      documenso.envelope.envelope_audit_log_find)

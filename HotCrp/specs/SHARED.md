# Shared specification: requests, sign-in, answers, roles

This file applies to every feature. Each feature has its own specification file. Together they describe a conference review system's HTTP API: what a caller sends and what it gets back. They never say how the system is built inside.

## Requests

- **Address:** every operation lives under `http://127.0.0.1:<PORT>/api/`, for example `GET /api/whoami`. In the feature files, paths are written without the `/api` prefix.
- **Paths:** a path segment written `{p}` is a paper number, for example `GET /api/3/paper`.
- **Query parameters:** `GET` requests take their parameters in the query string.
- **Request bodies:** each operation's specification says which body type it takes:
  - **JSON** (`Content-Type: application/json`), or
  - **form fields** (`Content-Type: application/x-www-form-urlencoded`).

## Signing in

- **Every request** carries `Authorization: Bearer <token>`.
- **Tokens and users** come from the users fixture (see the sign-in specification, F00).
- **Missing or unknown token:** the answer is HTTP 401, `{"ok": false, ...}`.

## Answers

Every answer is a JSON object with a boolean `ok`, **except a successful download**: where a specification says an operation returns raw content (a document such as a PDF, a CSV file, an offline form or plain text), the answer is that content itself, with no JSON and no `ok`. A refused download is an ordinary JSON failure.

- **Success:** `{"ok": true, ...}` plus the operation's fields. A successful answer may also contain `message_list` with warnings.
- **Failure:** `{"ok": false, "message_list": [...]}` with a suitable HTTP status. Each entry in `message_list` is an object:
  - `status`: an integer; 2 means error, 1 warning, below 1 information;
  - `message`: human-readable text;
  - `field`: optional; the name of the request field the message is about.

  **How many messages a failure carries.** Where a specification's error table gives the `field` as "none" (no field) and says nothing more about the messages, the failure carries **exactly one** message, without a `field`. A specification that says otherwise for a case (several messages, an empty `message_list`, or none at all) overrides this.

  The status codes used:

  | Status | Meaning |
  |---|---|
  | 400 | the request is invalid, or the action is not allowed in the current state |
  | 401 | not signed in |
  | 403 | the caller may not do this |
  | 404 | the object does not exist, or the caller may not know it exists |

- **Some operations report a refused change as HTTP 200 with `"ok": false`.** Each feature specification says where.
- **How answers are checked:**
  - the HTTP status;
  - `ok`;
  - the fields the specifications name;
  - for failures, the `field` names in `message_list`.

  The wording of `message` is never checked.
- **Absent fields:** a field the specification marks as omitted must be absent from the object, not `null`.

## Roles

- **`chair`:** runs the conference. Chairs can read and change settings and administer every paper.
- **`pc`:** a program committee member. Members can see submitted papers, review them and discuss them.
- **`sysadmin`:** a site administrator. In this specification it gives no rights beyond `chair`.
- **Author:** not a role. Any user listed as an author of a paper is an author *of that paper*.
- **Reviewer:** not a role. A user who has a review on a paper is a reviewer *of that paper*.

A user's roles are fixed by the users fixture.

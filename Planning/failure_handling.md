# Failure Handling

## User Errors

- Invalid login → error message
- Missing form fields → validation errors
- Unauthorized access → redirect

---

## System Errors

- Missing article → handled with 404
- Database errors → handled by Django

---

## Business Logic Failures

- Article not approved → hidden from readers
- Unauthorized edits → blocked

---

## API Failures

- Unauthorized API access → 401 response
- Invalid data → 400 response

---

## External Communication

- Email failures handled gracefully
- API POST failures do not crash system

---

## Defensive Programming

- Try/except blocks used for:
  - External API requests
  - Email sending
- Failures fail safely without breaking application

---

## Data Consistency

- Only approved articles visible to readers
- Role checks prevent invalid actions
- Data integrity enforced through validation
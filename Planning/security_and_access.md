# Security and Access Control

## Authentication

- Django authentication system used
- Login required for protected views

---

## Authorization (Role-Based)

### Reader
- Can only view articles and newsletters

### Journalist
- Can create, update, delete own articles
- Can create newsletters

### Editor
- Can approve articles
- Can update/delete any article

---

## Permissions

- Django groups used:
  - Reader group
  - Journalist group
  - Editor group

- Permissions assigned per group:
  - View
  - Add
  - Change
  - Delete

---

## Access Control Enforcement

- @login_required used for protected views
- @user_passes_test used for role-based restrictions
- API views use permission classes:
  - IsAuthenticated
  - Role-based access control

---

## Data Protection

- Passwords hashed using Django
- CSRF protection enabled
- Session-based authentication

---

## API Security

- Token-based authentication (JWT)
- Endpoints protected by role permissions

---

## Input Validation

- Django forms validate input
- Model constraints enforce integrity
- Serializers validate API data
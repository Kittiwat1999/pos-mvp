# Task Breakdown: POS Settings Module (MVP) — For AI Coding Agents

Structure: Each epic is broken down into tasks that an agent (such as Claude Code) can pick up one at a time, with dependencies and rough acceptance criteria.

---

## EPIC 1: Restaurant Profile

**Status.** Profile editing, validated logo uploads and optional phone numbers, and service-type toggles are implemented. Saved profile and service-type changes persist across restarts.

### 1.1 Database
- [x] Store profile values in `settings_str`. The settings migration also creates `settings_int` and `settings_bool`.
- [x] Store service types in `service_types` with an `active` flag on each row for the single-restaurant MVP.
- [x] Insert profile defaults only for missing settings at startup. An integration test verifies that saved profile values and service-type changes survive a restart.

### 1.2 Backend API
- [x] `GET /api/v1/settings/restaurant-profile` fetches the profile and service types.
- [x] `PATCH /api/v1/settings/restaurant-profile` updates supplied profile fields through `backend/app/repositories/restaurant_repo.py`. Logo uploads use shared S3-compatible storage with image type validation and resizing.
- [x] `PATCH /api/v1/settings/service_type/{service_type_id}` toggles an individual service type.
- [x] Enforce the 5 MB logo upload limit on the backend before image processing or storage.

### 1.3 Frontend (Settings > Restaurant Profile)
- [x] Name, phone, and address form with required-name and length validation.
- [x] Logo upload and preview with file type and 5 MB size validation.
- [x] Service-type switches and success/error feedback.
- [x] Validate optional phone number format in the form and API. Accept local and international numbers with 7 to 15 digits and common separators.

**Acceptance.** Edit the profile and toggle a service type. Verify both changes survive a page refresh and a backend restart.

## EPIC 2: Table Settings (No Zones)

**Status.** Listing, creation, editing, activation, safe deactivation, and capacity display on the staff floor are implemented.

### 2.1 Database
- [x] Keep table names unique in the single-restaurant MVP. The table name is the display identifier.
- [x] Store activation in `tables.active` and preserve table session history with a restricted foreign key.

### 2.2 Backend API
- [x] `GET /api/v1/settings/tables` lists tables with search, status and activation filters, and pagination.
- [x] `POST /api/v1/settings/tables` adds a table. `PATCH /api/v1/settings/tables/{table_id}` edits its name, capacity, or activation.
- [x] Validate capacity on updates using the same minimum as creation.
- [x] `DELETE /api/v1/settings/tables/{table_id}` deactivates the table and preserves its history. Both DELETE and PATCH reject deactivation while a session is open.
- [x] Reject attempts to open an inactive table on the backend.

### 2.3 Frontend (Settings > Tables)
- [x] Table list with search, activation filters, pagination, and add/edit/activation actions.
- [x] Edit table name and capacity. Display the operational status, which is updated by the table lifecycle.
- [x] Confirm deactivation, explain that history is preserved, and show the backend error when a session is open.
- [x] Exclude inactive tables from the staff floor.
- [x] Show capacity on the staff floor page.

**Acceptance.** Add a table and verify that the staff floor shows its name, capacity, and status. Verify that an inactive table cannot be opened and removal preserves session history.

## EPIC 3: Tax, Service Charge & Discounts

**Status.** Planned. Checkout settings and shared tax/discount calculation are still open.

### 3.1 Database
- [ ] Create a `tax_settings` table (`id`, `restaurant_id`, `service_charge_enabled`, `service_charge_percent`, `vat_enabled`, `vat_percent`, `vat_mode [inclusive/exclusive]`).
- [ ] Create a `quick_discounts` table (`id`, `restaurant_id`, `label`, `type [percent/fixed_amount]`, `value`, `is_active`, `sort_order`).

### 3.2 Backend API
- [ ] `GET/PUT /api/v1/settings/tax` — Read/edit service charge, VAT, and inclusive/exclusive mode.
- [ ] `GET/POST/PUT/DELETE /api/v1/settings/quick-discounts` — CRUD for quick discount buttons.
- [ ] Price calculation logic: Create a shared `calculateOrderTotal(subtotal, taxSettings)` function that supports both inclusive/exclusive modes and is shared with the order module.
- [ ] Validation: Percentages must be between 0 and 100; fixed discounts must not be negative.

### 3.3 Frontend (Settings > Tax & Discount)
- [ ] Toggle + percentage input for Service Charge.
- [ ] Toggle + percentage input for VAT.
- [ ] Radio buttons for selecting Inclusive/Exclusive (show a price calculation preview).
- [ ] Quick discount button management table (add/delete/reorder/toggle active).

**Acceptance:** Change the VAT/Service Charge settings, then open a new order; the total is calculated correctly according to the configured mode.

---

## EPIC 4: Payment Methods

**Status.** Planned. Checkout records `CASH` and `QR_PAYMENT`, and configurable methods and receiving details are still open.

### 4.1 Database
- [ ] Create a `payment_methods` table (`id`, `restaurant_id`, `type [cash/promptpay/credit_card]`, `is_enabled`).
- [ ] Create a `payment_receiving_info` table (`id`, `restaurant_id`, `bank_account_no`, `bank_name`, `qr_code_image_url`).

### 4.2 Backend API
- [ ] `GET/PUT /api/v1/settings/payment-methods` — Enable/disable each payment method.
- [ ] `GET/PUT /api/v1/settings/payment-info` — Manage the bank account number/QR image.
- [ ] `POST /api/v1/settings/payment-info/qr-upload` — Upload a QR Code image (validate the image).

### 4.3 Frontend (Settings > Payment Methods)
- [ ] Toggle switches: Cash / PromptPay.
- [ ] Form for entering the bank account number + bank name.
- [ ] Upload + preview the QR Code image.
- [ ] Display a warning if PromptPay is enabled but a QR image has not been uploaded.

**Acceptance:** Enable PromptPay + upload a QR image; the payment screen displays the QR code correctly for customers to scan.

---

## EPIC 5: User & Staff Roles

**Status.** Planned. Username/password JWT authentication exists. Staff PIN login, staff management, and role-based access are still open.

### 5.1 Database
- [ ] Create a `staff_users` table (`id`, `restaurant_id`, `name`, `pin_hash`, `role [admin/staff]`, `is_active`, `created_at`).
- [ ] Index/constraint: PINs must be unique within the same restaurant.
- [ ] Create a `role_permissions` table (`role`, `permission_key`) or define a hardcoded permission map in the backend (dynamic permissions are not required for the MVP).

### 5.2 Backend API
- [ ] `GET/POST/PUT/DELETE /api/v1/settings/staff` — CRUD for staff (hash the PIN before storing it; never return `pin_hash`).
- [ ] `POST /api/v1/auth/pin-login` — Log in with a PIN to access the POS terminal.
- [ ] Authorization middleware by role: admin can access all endpoints; staff can access only order/table endpoints (block sales reports/settings endpoints).

### 5.3 Frontend (Settings > Staff & Roles)
- [ ] Staff list table + buttons to add/edit/deactivate staff.
- [ ] Add-staff form: name, role selection, PIN setup (4–6 digits, confirm PIN).
- [ ] PIN login page for staff when starting the terminal.
- [ ] Hide menus/buttons that staff are not authorized to use (such as total sales reports and Settings).

**Acceptance:** Create a staff user with the staff role → Log in with the PIN → The user cannot access Settings or sales reports (both the UI hides them and the backend blocks them).

---

## Recommended Implementation Sequence

1. Close the restaurant profile persistence and table settings gaps in Epics 1 and 2.
2. Implement staff roles and backend authorization in Epic 5 before giving staff access to the new settings.
3. Implement tax, service charge, and discounts in Epic 3 with shared checkout calculations.
4. Implement payment method settings in Epic 4 and connect them to checkout.

## Notes for the Agent
- All endpoints that modify data should have at least an audit log (who, when, what changed) for future review.
- Every form should validate on both the frontend and backend (never rely on frontend validation alone).
- Unit tests are recommended for the tax/discount calculation function (`calculateOrderTotal`) because it directly affects money.

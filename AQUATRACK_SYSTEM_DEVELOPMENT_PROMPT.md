# AQUATRACK: COMMUNITY WATER AND BILLING MONITORING SYSTEM
## FULL SYSTEM DEVELOPMENT PROMPT

Act as a professional full-stack software developer, UI/UX designer, database architect, and system analyst.

Develop a fully functional, responsive, and user-friendly web-based system named **AquaTrack – Community Water and Billing Monitoring System**.

### I. PROJECT BACKGROUND

The community currently manages its water distribution and billing operations manually. Water consumption is recorded manually, monthly bills are calculated manually, and customer payment records are maintained through handwritten documents or spreadsheets.

This process creates several challenges:

- Time-consuming recording of water consumption.
- Errors in manually calculating water bills.
- Difficulty tracking unpaid and overdue bills.
- Difficulty retrieving previous consumption and payment records.
- Risk of losing or damaging important documents.
- Lack of centralized monitoring and reporting.
- Difficulty monitoring overall community water consumption and revenue.

AquaTrack aims to solve these problems by providing a centralized digital platform that automates water billing calculations, stores all records in a database, and simplifies the management of community water services.

### II. PROJECT OBJECTIVES

1. Digitize the recording of water meter readings.
2. Automatically calculate monthly water consumption and billing.
3. Maintain organized records of residents and water connections.
4. Monitor payments, unpaid balances, and overdue accounts.
5. Provide administrators with a centralized dashboard.
6. Allow consumers to view their consumption and billing history.
7. Generate printable billing statements and reports.
8. Securely store and manage all system records.

### III. USER ROLES

Implement role-based authentication with two primary user roles.

**A. ADMINISTRATOR**

The administrator has access to the entire management system.

Responsibilities:
- Manage resident and consumer accounts.
- Register new water connections.
- Record monthly water meter readings.
- Generate water bills automatically.
- Manage payment transactions.
- Monitor unpaid and overdue accounts.
- Generate reports.
- Manage water rates and billing configurations.
- Manage system users and administrator accounts.
- View system activity logs.

**B. CONSUMER / RESIDENT**

Consumers can access their personal water account.

Features:
- View personal dashboard.
- View current water consumption.
- View current and previous bills.
- View payment status.
- View payment history.
- Download or print billing statements.
- View monthly water consumption history.
- Update permitted account information.
- Receive billing notifications and announcements.

Consumers must only access their own records.

### IV. CORE SYSTEM MODULES

#### 1. Dashboard Management

Create an interactive dashboard for administrators displaying:

- Total registered consumers.
- Total active water connections.
- Total water consumption for the current billing period.
- Total bills generated.
- Total collected payments.
- Total outstanding balances.
- Number of unpaid accounts.
- Number of overdue accounts.

Include visual analytics:
- Monthly water consumption bar chart.
- Monthly revenue and collection chart.
- Paid versus unpaid billing chart.
- Recent transactions.
- Recent meter readings.
- Accounts requiring attention.

#### 2. Consumer Management

Allow administrators to:

- Register consumers.
- Edit consumer information.
- View consumer profiles.
- Activate or deactivate accounts.
- Search and filter consumers.
- View individual billing history.

Consumer information should include:

- Consumer ID.
- First name.
- Last name.
- Contact number.
- Email address (optional).
- Complete address.
- Connection or meter number.
- Account registration date.
- Account status.

Each consumer must have a unique consumer ID and water meter number.

#### 3. Water Meter Reading Management

Develop a module for recording monthly water meter readings.

Required information:

- Reading ID.
- Consumer ID.
- Meter number.
- Previous meter reading.
- Current meter reading.
- Reading date.
- Billing period.
- Recorded by.

The system must automatically calculate water consumption using:

Water Consumption = Current Meter Reading - Previous Meter Reading

Validation rules:
- Current reading cannot be lower than the previous reading.
- Prevent duplicate readings for the same consumer and billing period.
- Display previous readings for reference.
- Allow authorized administrators to correct readings with an audit trail.
- Store all historical readings in the database.

#### 4. Automated Water Billing Management

Develop an automated billing system.

When a new meter reading is saved, the system should calculate the consumer's water consumption and generate the corresponding bill.

Billing calculation must use configurable water rates.

Example:

- Basic charge: ₱100
- Consumption rate: ₱20 per cubic meter
- Consumption: 10 cubic meters

Sample calculation:

Water Charge = 10 × ₱20 = ₱200

Total Bill = ₱100 + ₱200 = ₱300

IMPORTANT:
The example rates are placeholders only. Allow administrators to configure actual community water rates, minimum charges, additional fees, penalties, and applicable billing rules.

Billing information should include:

- Bill ID.
- Consumer ID.
- Billing period.
- Previous reading.
- Current reading.
- Total consumption.
- Basic charge.
- Consumption charge.
- Additional fees.
- Penalties, if applicable.
- Previous outstanding balance, if applicable.
- Total amount due.
- Due date.
- Payment status.

Payment statuses:
- Unpaid
- Partially Paid
- Paid
- Overdue

Prevent duplicate bills for the same consumer and billing period.

#### 5. Payment Management

Allow administrators to record and monitor consumer payments.

Payment information:
- Payment ID.
- Bill ID.
- Consumer ID.
- Payment date.
- Amount paid.
- Payment method.
- Reference number (optional).
- Received by.
- Remarks.

Payment methods may include:
- Cash
- GCash
- Maya
- Bank Transfer
- Other

The system must automatically update the remaining balance and billing status after a payment is recorded.

Support partial payments and multiple payments for one bill.

Generate a printable payment receipt after successful recording of a payment.

Do not claim automatic e-wallet integration unless an authorized payment API is implemented. Manual recording of e-wallet payments must be supported.

#### 6. Billing Statement Management

Generate professional billing statements containing:

- Community water service name and logo.
- Consumer information.
- Meter number.
- Billing period.
- Previous reading.
- Current reading.
- Total cubic meters consumed.
- Itemized charges.
- Previous balance.
- Total amount due.
- Payment deadline.
- Payment status.

Allow administrators to print or download billing statements.

#### 7. Reports and Analytics

Generate reports for:

- Monthly water consumption.
- Monthly billing statements.
- Monthly collection reports.
- Unpaid accounts.
- Overdue accounts.
- Consumer payment history.
- Water revenue reports.
- Annual water consumption.
- Total outstanding balances.

Allow exporting reports to PDF and CSV/Excel where appropriate.

Include date filters, monthly filters, and consumer search.

#### 8. Notifications and Announcements

Provide notification features for:

- Newly generated bills.
- Upcoming payment deadlines.
- Overdue bills.
- Recorded payments.
- Community water service announcements.
- Scheduled maintenance or interruptions.

Notifications should be available inside the system. Email or SMS notifications can be implemented through appropriate services if configured.

#### 9. Water Rate Configuration

Allow administrators to configure:

- Basic monthly charge.
- Price per cubic meter.
- Minimum consumption charge.
- Additional service fees.
- Late payment penalties.
- Billing due dates.
- Billing cycle.

Maintain historical rate records so changes in rates do not modify previously generated bills.

#### 10. Audit Logs

Record important administrative activities, including:

- User login and logout.
- Consumer registration and account updates.
- Meter reading entries and corrections.
- Bill generation.
- Payment recording.
- Water rate changes.
- Record deletion or deactivation.

Include timestamps and the user responsible for each activity.

### V. DATABASE DESIGN

Use a relational database with properly structured tables.

Suggested tables:

1. users
2. consumers
3. water_meters
4. meter_readings
5. billing_periods
6. water_rates
7. bills
8. payments
9. notifications
10. announcements
11. audit_logs

Implement:
- Primary keys and foreign keys.
- Proper relationships.
- Unique constraints.
- Data validation.
- Appropriate database indexes.
- Referential integrity.

Avoid duplicated and unnecessary records.

### VI. TECHNICAL REQUIREMENTS

Develop the system using:

- Backend: Python with Flask.
- Frontend: HTML5, CSS3, JavaScript, and Bootstrap.
- Database: MySQL.
- Database connection: SQLAlchemy or an appropriate database connector.
- Charts: Chart.js.
- Icons: Bootstrap Icons or Font Awesome.

The application must be responsive and compatible with desktop, tablet, and mobile devices.

### VII. OBJECT-ORIENTED PROGRAMMING REQUIREMENTS

The project must demonstrate proper Object-Oriented Programming principles.

Use organized classes such as:

- User
- Administrator
- Consumer
- WaterMeter
- MeterReading
- WaterRate
- Bill
- Payment
- Notification
- ReportGenerator

Implement the four pillars of OOP:

1. Encapsulation – Protect data through classes, private or protected attributes where appropriate, and controlled methods.
2. Abstraction – Hide unnecessary implementation details through clearly defined interfaces and methods.
3. Inheritance – Use appropriate parent-child class relationships, such as Administrator and Consumer inheriting from User.
4. Polymorphism – Implement methods that behave differently depending on the object or class.

Additional requirements:
- Use modular programming.
- Separate business logic from routes and user interfaces.
- Implement reusable classes and methods.
- Apply exception handling.
- Follow clean coding practices.
- Include documentation and meaningful comments.

### VIII. SECURITY REQUIREMENTS

Implement:

- Secure password hashing.
- Role-based access control.
- Session management.
- Input validation and sanitization.
- CSRF protection.
- SQL injection prevention.
- Secure authentication.
- Password reset functionality.
- Account protection.
- Audit logs for sensitive operations.

Never store passwords in plain text.

### IX. USER INTERFACE AND DESIGN

Create a modern, professional, clean, and intuitive interface.

Design direction:
- Primary color: Water blue.
- Secondary color: Navy blue.
- Accent color: Aqua or light cyan.
- Background: White or light gray.

Use:
- Sidebar navigation.
- Top navigation bar.
- Dashboard summary cards.
- Interactive charts.
- Organized tables.
- Search and filter functionality.
- Confirmation dialogs.
- Clear status indicators.
- Responsive layouts.

The interface should be simple enough for community administrators who may have limited technical experience.

### X. DEVELOPMENT RULES

1. Build a fully functional system, not just a UI prototype.
2. Every button, form, navigation item, and action must work.
3. Connect all modules to the database.
4. Ensure that billing calculations are accurate.
5. Implement proper validation and error handling.
6. Use realistic sample data for testing.
7. Ensure that all records persist after logging out or restarting the application.
8. Avoid hardcoded billing rates.
9. Maintain accurate financial and consumption records.
10. Do not generate fake dashboard statistics when database records are available.

### XI. EXPECTED DELIVERABLES

Provide:

1. Complete project folder structure.
2. Database schema and SQL scripts.
3. Full backend source code.
4. Frontend templates and styling.
5. Authentication and authorization.
6. Functional administrator dashboard.
7. Functional consumer dashboard.
8. Automated billing engine.
9. Meter reading and payment modules.
10. Reports and printable statements.
11. Sample database records.
12. Installation and setup instructions.
13. Testing procedures.
14. UML class diagram.
15. Documentation of OOP implementation.

### XII. DEVELOPMENT APPROACH

Develop the project in phases.

Phase 1 – Project setup and database configuration.

Phase 2 – Authentication and role management.

Phase 3 – Consumer management.

Phase 4 – Water meter reading management.

Phase 5 – Automated billing calculations.

Phase 6 – Payment and receipt management.

Phase 7 – Dashboard and analytics.

Phase 8 – Reports and notifications.

Phase 9 – Testing, security, and validation.

Phase 10 – Deployment and documentation.

Before implementing each phase, explain its purpose, required files, and database changes. Provide complete, working code and exact setup instructions.

**FINAL GOAL:**

Create AquaTrack as a reliable and practical community water management system that replaces manual water consumption recording and manual bill calculations with an organized, automated, secure, and database-driven solution.
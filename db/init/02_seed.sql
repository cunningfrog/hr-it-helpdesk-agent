-- =====================================================================
-- Seed data (fictional company "Northwind Labs"). All people, numbers and
-- identifiers below are made up for the demo.
-- =====================================================================

INSERT INTO hr.leave_types (code, name, annual_entitlement, carry_forward_max, description) VALUES
 ('EL',  'Earned Leave',      18, 30, 'Accrues at 1.5 days per month. Up to 30 days can be carried into the next year.'),
 ('SL',  'Sick Leave',        12,  0, 'For illness or medical appointments. Does not carry forward.'),
 ('CL',  'Casual Leave',       8,  0, 'For personal errands and short absences. Does not carry forward.'),
 ('PTL', 'Paternity Leave',   10,  0, 'Granted once per child, within 6 months of birth or adoption.'),
 ('ML',  'Maternity Leave',  182,  0, '26 weeks of paid leave as per the Maternity Benefit Act.');

-- Managers first (manager_id references must exist).
INSERT INTO hr.employees (employee_id, full_name, work_email, department, job_title, manager_id, location, employment_type, date_of_joining, status,
                          personal_email, personal_phone, pan_number, bank_account, home_address, date_of_birth, annual_salary_inr) VALUES
 ('E101', 'Ananya Iyer',     'ananya.iyer@northwindlabs.example',     'Engineering',     'VP Engineering',            NULL,   'Bengaluru', 'Full-time', '2019-04-01', 'Active',
  'ananya.iyer84@gmail.com', '+91 98450 11223', 'AKCPI4821F', '50100234567891', '14, 2nd Cross, Indiranagar, Bengaluru 560038', '1984-07-12', 6200000),
 ('E106', 'Vikram Malhotra', 'vikram.malhotra@northwindlabs.example', 'Human Resources', 'HR Manager',                NULL,   'Gurugram',  'Full-time', '2020-01-15', 'Active',
  'vikram.m@outlook.com',    '+91 98110 44556', 'BQLPM7712K', '60200345678912', 'B-402, DLF Phase 3, Gurugram 122002',          '1986-03-03', 3400000),
 ('E109', 'Sanjay Kulkarni', 'sanjay.kulkarni@northwindlabs.example', 'IT',              'IT Operations Lead',        NULL,   'Pune',      'Full-time', '2018-09-10', 'Active',
  'sanjay.k@yahoo.com',      '+91 98220 77889', 'CMNPK3390L', '70300456789123', 'Flat 7, Kothrud, Pune 411038',                 '1982-11-21', 3000000);

INSERT INTO hr.employees (employee_id, full_name, work_email, department, job_title, manager_id, location, employment_type, date_of_joining, status,
                          personal_email, personal_phone, pan_number, bank_account, home_address, date_of_birth, annual_salary_inr) VALUES
 ('E102', 'Rahul Verma',     'rahul.verma@northwindlabs.example',     'Engineering',     'Senior Software Engineer',  'E101', 'Bengaluru', 'Full-time', '2021-06-14', 'Active',
  'rahulverma.dev@gmail.com', '+91 99000 12345', 'DXRPV5521M', '80400567891234', '221, HSR Layout Sector 2, Bengaluru 560102',  '1994-02-18', 2800000),
 ('E103', 'Meera Pillai',    'meera.pillai@northwindlabs.example',    'Engineering',     'ML Engineer',               'E101', 'Bengaluru', 'Full-time', '2022-08-01', 'Active',
  'meera.p@gmail.com',       '+91 99001 23456', 'EYTPP6632N', '90500678912345', '9, Koramangala 5th Block, Bengaluru 560095',  '1996-05-30', 2400000),
 ('E104', 'Arjun Reddy',     'arjun.reddy@northwindlabs.example',     'Engineering',     'Software Engineer',         'E101', 'Hyderabad', 'Full-time', '2023-07-17', 'Active',
  'arjun.reddy@gmail.com',   '+91 90000 34567', 'FZUPR7743P', '10600789123456', 'Plot 12, Gachibowli, Hyderabad 500032',       '1998-09-09', 1600000),
 ('E105', 'Kavya Menon',     'kavya.menon@northwindlabs.example',     'Product',         'Product Manager',           'E101', 'Bengaluru', 'Full-time', '2021-11-08', 'Active',
  'kavya.menon@icloud.com',  '+91 97400 45678', 'GAVPM8854Q', '20700891234567', '33, Jayanagar 4th Block, Bengaluru 560011',   '1993-12-01', 3100000),
 ('E107', 'Neha Gupta',      'neha.gupta@northwindlabs.example',      'Human Resources', 'HR Business Partner',       'E106', 'Gurugram',  'Full-time', '2022-03-21', 'Active',
  'neha.g@gmail.com',        '+91 98100 56789', 'HBWPG9965R', '30800912345678', 'C-12, Sushant Lok 1, Gurugram 122009',        '1995-06-25', 1500000),
 ('E108', 'Rohan Das',       'rohan.das@northwindlabs.example',       'Finance',         'Finance Analyst',           'E106', 'Kolkata',   'Full-time', '2024-01-08', 'Active',
  'rohan.das@gmail.com',     '+91 98300 67890', 'JCXPD1076S', '40901023456789', '5A, Salt Lake Sector 1, Kolkata 700064',      '1997-04-14', 1300000),
 ('E110', 'Ishaan Chatterjee','ishaan.chatterjee@northwindlabs.example','IT',             'IT Support Engineer',       'E109', 'Pune',      'Full-time', '2023-02-13', 'Active',
  'ishaan.c@gmail.com',      '+91 98500 78901', 'KDYPC2187T', '51012134567890', '18, Baner Road, Pune 411045',                 '1999-01-19', 900000),
 ('E111', 'Fatima Sheikh',   'fatima.sheikh@northwindlabs.example',   'Design',          'Product Designer',          'E101', 'Mumbai',    'Full-time', '2022-10-03', 'Active',
  'fatima.s@gmail.com',      '+91 98200 89012', 'LEZPS3298U', '61123245678901', '702, Bandra West, Mumbai 400050',             '1996-08-08', 2000000),
 ('E112', 'Aditya Joshi',    'aditya.joshi@northwindlabs.example',    'Engineering',     'Software Engineering Intern','E101', 'Bengaluru', 'Intern',    '2026-07-01', 'Active',
  'aditya.joshi@gmail.com',  '+91 98860 90123', 'MFAPJ4309V', '71234356789012', '41, Whitefield, Bengaluru 560066',            '2004-10-30', 480000);

-- 2026 leave balances (remaining = entitled + carried_forward - used)
INSERT INTO hr.leave_balances (employee_id, leave_year, leave_type, entitled, carried_forward, used) VALUES
 ('E101', 2026, 'EL', 18, 12,  8), ('E101', 2026, 'SL', 12, 0, 2), ('E101', 2026, 'CL', 8, 0, 4),
 ('E102', 2026, 'EL', 18,  4,  9), ('E102', 2026, 'SL', 12, 0, 3), ('E102', 2026, 'CL', 8, 0, 5),
 ('E103', 2026, 'EL', 18,  6, 15), ('E103', 2026, 'SL', 12, 0, 1), ('E103', 2026, 'CL', 8, 0, 2),
 ('E104', 2026, 'EL', 18,  0,  6), ('E104', 2026, 'SL', 12, 0, 4), ('E104', 2026, 'CL', 8, 0, 3),
 ('E105', 2026, 'EL', 18, 10, 12), ('E105', 2026, 'SL', 12, 0, 6), ('E105', 2026, 'CL', 8, 0, 8),
 ('E106', 2026, 'EL', 18, 15, 10), ('E106', 2026, 'SL', 12, 0, 0), ('E106', 2026, 'CL', 8, 0, 3),
 ('E107', 2026, 'EL', 18,  2,  7), ('E107', 2026, 'SL', 12, 0, 5), ('E107', 2026, 'CL', 8, 0, 6),
 ('E108', 2026, 'EL', 18,  0,  4), ('E108', 2026, 'SL', 12, 0, 2), ('E108', 2026, 'CL', 8, 0, 1),
 ('E109', 2026, 'EL', 18, 20, 14), ('E109', 2026, 'SL', 12, 0, 3), ('E109', 2026, 'CL', 8, 0, 2),
 ('E110', 2026, 'EL', 18,  0, 11), ('E110', 2026, 'SL', 12, 0, 7), ('E110', 2026, 'CL', 8, 0, 4),
 ('E111', 2026, 'EL', 18,  8,  5), ('E111', 2026, 'SL', 12, 0, 1), ('E111', 2026, 'CL', 8, 0, 2),
 ('E112', 2026, 'EL',  9,  0,  2), ('E112', 2026, 'SL',  6, 0, 1), ('E112', 2026, 'CL', 4, 0, 1),
 ('E103', 2026, 'PTL', 10, 0,  0);

INSERT INTO hr.leave_requests (employee_id, leave_type, start_date, end_date, days, status, reason, created_at) VALUES
 ('E102', 'EL', '2026-12-24', '2026-12-31', 6, 'Pending',   'Year-end family trip',        '2026-12-02 10:15+05:30'),
 ('E102', 'SL', '2026-10-06', '2026-10-07', 2, 'Approved',  'Fever',                       '2026-10-06 08:30+05:30'),
 ('E105', 'EL', '2026-12-28', '2027-01-02', 4, 'Pending',   'Vacation',                    '2026-12-05 14:00+05:30'),
 ('E105', 'CL', '2026-11-14', '2026-11-14', 1, 'Approved',  'Personal work',               '2026-11-10 09:00+05:30'),
 ('E103', 'EL', '2026-09-01', '2026-09-12', 10, 'Approved', 'Wedding',                     '2026-08-01 11:00+05:30'),
 ('E104', 'CL', '2026-12-19', '2026-12-19', 1, 'Pending',   'Bank work',                   '2026-12-12 17:20+05:30'),
 ('E110', 'SL', '2026-11-20', '2026-11-21', 2, 'Rejected',  'No medical certificate for 3rd consecutive sick leave', '2026-11-19 07:45+05:30'),
 ('E107', 'EL', '2026-12-22', '2026-12-23', 2, 'Approved',  'Travel',                      '2026-12-01 12:00+05:30');

INSERT INTO hr.it_assets (asset_tag, employee_id, asset_type, model, serial_number, assigned_on, warranty_until) VALUES
 ('NWL-LT-0101', 'E101', 'Laptop',  'MacBook Pro 14" M3 Pro',   'C02XK1LMMD6T', '2024-01-10', '2027-01-09'),
 ('NWL-LT-0102', 'E102', 'Laptop',  'MacBook Pro 14" M2',       'C02WQ2PLMD6R', '2023-06-01', '2026-05-31'),
 ('NWL-MN-0102', 'E102', 'Monitor', 'Dell U2723QE 27"',         'CN0F9K7R8231', '2023-06-01', '2026-05-31'),
 ('NWL-LT-0103', 'E103', 'Laptop',  'Lenovo ThinkPad P1 Gen 6', 'PF4ABCD1',     '2024-03-15', '2027-03-14'),
 ('NWL-LT-0104', 'E104', 'Laptop',  'Dell Latitude 7440',       '7GHT2X3',      '2023-07-17', '2026-07-16'),
 ('NWL-LT-0105', 'E105', 'Laptop',  'MacBook Air 13" M3',       'C02ZT9MNQ6L4', '2024-11-20', '2027-11-19'),
 ('NWL-LT-0110', 'E110', 'Laptop',  'Dell Latitude 5440',       '9JKL3M4',      '2023-02-13', '2026-02-12'),
 ('NWL-LT-0112', 'E112', 'Laptop',  'Lenovo ThinkPad E14',      'PF5WXYZ9',     '2026-07-01', '2029-06-30');

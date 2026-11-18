CREATE TABLE IF NOT EXISTS assets (
	id INTEGER NOT NULL,
	name VARCHAR(200) NOT NULL,
	asset_type VARCHAR(100) NOT NULL,
	value NUMERIC(12, 2),
	purchase_date DATE,
	notes VARCHAR(500),
	PRIMARY KEY (id)
);

CREATE INDEX IF NOT EXISTS ix_assets_id ON assets (id);

CREATE TABLE IF NOT EXISTS company_settings (
	id INTEGER NOT NULL,
	company_name VARCHAR(200) NOT NULL,
	ntn_number VARCHAR(50),
	address VARCHAR(500),
	phone VARCHAR(100),
	email VARCHAR(150),
	letterhead_path VARCHAR(1000),
	PRIMARY KEY (id)
);

CREATE TABLE IF NOT EXISTS credits (
	id INTEGER NOT NULL,
	direction VARCHAR(20) NOT NULL,
	party_name VARCHAR(200) NOT NULL,
	amount NUMERIC(12, 2) NOT NULL,
	date DATE NOT NULL,
	description TEXT,
	status VARCHAR(20) NOT NULL,
	PRIMARY KEY (id)
);

CREATE INDEX IF NOT EXISTS ix_credits_id ON credits (id);

CREATE TABLE IF NOT EXISTS customers (
	id INTEGER NOT NULL,
	name VARCHAR(200) NOT NULL,
	requires_pr_number BOOLEAN DEFAULT '1' NOT NULL,
	PRIMARY KEY (id)
);

CREATE INDEX IF NOT EXISTS ix_customers_id ON customers (id);

CREATE TABLE IF NOT EXISTS expenses (
	id INTEGER NOT NULL,
	date DATE NOT NULL,
	category VARCHAR(100) NOT NULL,
	description TEXT,
	amount NUMERIC(12, 2) NOT NULL,
	paid_by VARCHAR(200),
	PRIMARY KEY (id)
);

CREATE INDEX IF NOT EXISTS ix_expenses_id ON expenses (id);

CREATE TABLE IF NOT EXISTS items (
	id INTEGER NOT NULL,
	description VARCHAR(500) NOT NULL,
	uom VARCHAR(50) NOT NULL,
	default_rate NUMERIC(12, 2),
	is_active BOOLEAN NOT NULL,
	PRIMARY KEY (id)
);

CREATE INDEX IF NOT EXISTS ix_items_id ON items (id);

CREATE TABLE IF NOT EXISTS branches (
	id INTEGER NOT NULL,
	customer_id INTEGER NOT NULL,
	name VARCHAR(200) NOT NULL,
	address VARCHAR(300),
	site_id VARCHAR(100),
	PRIMARY KEY (id),
	FOREIGN KEY(customer_id) REFERENCES customers (id)
);

CREATE INDEX IF NOT EXISTS ix_branches_id ON branches (id);

CREATE TABLE IF NOT EXISTS jobs (
	id INTEGER NOT NULL,
	branch_id INTEGER NOT NULL,
	job_number VARCHAR(50) NOT NULL,
	complaint_date DATE,
	complaint_description TEXT,
	pr_number VARCHAR(100),
	status VARCHAR(50) NOT NULL,
	created_at DATETIME NOT NULL,
	PRIMARY KEY (id),
	FOREIGN KEY(branch_id) REFERENCES branches (id),
	UNIQUE (job_number)
);

CREATE INDEX IF NOT EXISTS ix_jobs_id ON jobs (id);

CREATE TABLE IF NOT EXISTS documents (
	id INTEGER NOT NULL,
	job_id INTEGER NOT NULL,
	document_type VARCHAR(50) NOT NULL,
	file_name VARCHAR(500) NOT NULL,
	file_path VARCHAR(1000) NOT NULL,
	uploaded_at DATETIME NOT NULL,
	PRIMARY KEY (id),
	FOREIGN KEY(job_id) REFERENCES jobs (id)
);

CREATE INDEX IF NOT EXISTS ix_documents_id ON documents (id);

CREATE TABLE IF NOT EXISTS quotations (
	id INTEGER NOT NULL,
	job_id INTEGER,
	reference_number VARCHAR(50) NOT NULL,
	date DATE NOT NULL,
	ntn_number VARCHAR(50),
	pr_number VARCHAR(100),
	customer_name VARCHAR(200) NOT NULL,
	branch_name VARCHAR(200) NOT NULL,
	customer_id INTEGER,
	branch_id INTEGER,
	assigned_by VARCHAR(200),
	subject VARCHAR(500),
	description TEXT,
	total_amount NUMERIC(12, 2) NOT NULL,
	payment_terms TEXT NOT NULL,
	validity VARCHAR(100) NOT NULL,
	job_completion VARCHAR(200) NOT NULL,
	status VARCHAR(50) NOT NULL,
	created_at DATETIME NOT NULL,
	PRIMARY KEY (id),
	FOREIGN KEY(job_id) REFERENCES jobs (id),
	UNIQUE (reference_number),
	FOREIGN KEY(customer_id) REFERENCES customers (id),
	FOREIGN KEY(branch_id) REFERENCES branches (id)
);

CREATE INDEX IF NOT EXISTS ix_quotations_id ON quotations (id);

CREATE TABLE IF NOT EXISTS invoices (
	id INTEGER NOT NULL,
	quotation_id INTEGER NOT NULL,
	invoice_number VARCHAR(50) NOT NULL,
	invoice_date DATE NOT NULL,
	customer_name VARCHAR(200) NOT NULL,
	branch_name VARCHAR(200) NOT NULL,
	customer_id INTEGER,
	branch_id INTEGER,
	assigned_by VARCHAR(200),
	pr_number VARCHAR(100),
	subject VARCHAR(500),
	total_amount NUMERIC(12, 2) NOT NULL,
	payment_terms VARCHAR(300) NOT NULL,
	status VARCHAR(50) NOT NULL,
	created_at DATETIME NOT NULL,
	PRIMARY KEY (id),
	UNIQUE (quotation_id),
	FOREIGN KEY(quotation_id) REFERENCES quotations (id),
	UNIQUE (invoice_number),
	FOREIGN KEY(customer_id) REFERENCES customers (id),
	FOREIGN KEY(branch_id) REFERENCES branches (id)
);

CREATE INDEX IF NOT EXISTS ix_invoices_id ON invoices (id);

CREATE TABLE IF NOT EXISTS quotation_items (
	id INTEGER NOT NULL,
	quotation_id INTEGER NOT NULL,
	sr_no INTEGER NOT NULL,
	item_id INTEGER,
	description VARCHAR(500) NOT NULL,
	qty NUMERIC(12, 2) NOT NULL,
	uom VARCHAR(50) NOT NULL,
	unit_rate NUMERIC(12, 2) NOT NULL,
	amount NUMERIC(12, 2) NOT NULL,
	PRIMARY KEY (id),
	FOREIGN KEY(quotation_id) REFERENCES quotations (id),
	FOREIGN KEY(item_id) REFERENCES items (id)
);

CREATE INDEX IF NOT EXISTS ix_quotation_items_id ON quotation_items (id);

CREATE TABLE IF NOT EXISTS quotation_revisions (
	id INTEGER NOT NULL,
	quotation_id INTEGER NOT NULL,
	revision_number INTEGER NOT NULL,
	description TEXT NOT NULL,
	created_at DATETIME NOT NULL,
	PRIMARY KEY (id),
	FOREIGN KEY(quotation_id) REFERENCES quotations (id)
);

CREATE INDEX IF NOT EXISTS ix_quotation_revisions_id ON quotation_revisions (id);

CREATE INDEX IF NOT EXISTS ix_quotation_revisions_quotation_id ON quotation_revisions (quotation_id);

CREATE TABLE IF NOT EXISTS invoice_items (
	id INTEGER NOT NULL,
	invoice_id INTEGER NOT NULL,
	sr_no INTEGER NOT NULL,
	description VARCHAR(500) NOT NULL,
	qty NUMERIC(12, 2) NOT NULL,
	uom VARCHAR(50) NOT NULL,
	unit_rate NUMERIC(12, 2) NOT NULL,
	amount NUMERIC(12, 2) NOT NULL,
	PRIMARY KEY (id),
	FOREIGN KEY(invoice_id) REFERENCES invoices (id)
);

CREATE INDEX IF NOT EXISTS ix_invoice_items_id ON invoice_items (id);

CREATE TABLE IF NOT EXISTS payments (
	id INTEGER NOT NULL,
	invoice_id INTEGER NOT NULL,
	amount NUMERIC(12, 2) NOT NULL,
	payment_date DATE,
	payment_reference VARCHAR(200),
	status VARCHAR(50) NOT NULL,
	notes VARCHAR(1000),
	created_at DATETIME NOT NULL,
	PRIMARY KEY (id),
	FOREIGN KEY(invoice_id) REFERENCES invoices (id)
);

CREATE INDEX IF NOT EXISTS ix_payments_id ON payments (id);

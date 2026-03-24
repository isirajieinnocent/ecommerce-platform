package model

import "time"

type Payment struct {
	ID              string    `db:"id" json:"id"`
	OrderID         string    `db:"order_id" json:"order_id"`
	UserID          string    `db:"user_id" json:"user_id"`
	Amount          int64     `db:"amount" json:"amount"` // in cents
	Currency        string    `db:"currency" json:"currency"`
	Status          string    `db:"status" json:"status"`
	PaymentMethod   string    `db:"payment_method" json:"payment_method"`
	StripePaymentID string    `db:"stripe_payment_id" json:"stripe_payment_id"`
	ClientSecret    string    `db:"client_secret" json:"client_secret,omitempty"`
	RefundID        string    `db:"refund_id" json:"refund_id,omitempty"`
	FailureReason   string    `db:"failure_reason" json:"failure_reason,omitempty"`
	Metadata        string    `db:"metadata" json:"metadata,omitempty"`
	CreatedAt       time.Time `db:"created_at" json:"created_at"`
	UpdatedAt       time.Time `db:"updated_at" json:"updated_at"`
}

const (
	StatusPending    = "pending"
	StatusSucceeded  = "succeeded"
	StatusFailed     = "failed"
	StatusRefunded   = "refunded"
	StatusCancelled  = "cancelled"
)

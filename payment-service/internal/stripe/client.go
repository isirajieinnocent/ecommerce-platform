package stripe

import (
	"github.com/stripe/stripe-go/v76"
	"github.com/stripe/stripe-go/v76/paymentintent"
	"github.com/stripe/stripe-go/v76/refund"
)

type Client struct {
	apiKey string
}

func NewClient(apiKey string) *Client {
	stripe.Key = apiKey
	return &Client{apiKey: apiKey}
}

type CreateIntentParams struct {
	Amount      int64
	Currency    string
	OrderID     string
	UserID      string
	Description string
}

type PaymentIntentResult struct {
	ID           string
	ClientSecret string
	Status       string
}

func (c *Client) CreatePaymentIntent(params CreateIntentParams) (*PaymentIntentResult, error) {
	p := &stripe.PaymentIntentParams{
		Amount:      stripe.Int64(params.Amount),
		Currency:    stripe.String(params.Currency),
		Description: stripe.String(params.Description),
		AutomaticPaymentMethods: &stripe.PaymentIntentAutomaticPaymentMethodsParams{
			Enabled: stripe.Bool(true),
		},
	}
	p.AddMetadata("order_id", params.OrderID)
	p.AddMetadata("user_id", params.UserID)

	pi, err := paymentintent.New(p)
	if err != nil {
		return nil, err
	}

	return &PaymentIntentResult{
		ID:           pi.ID,
		ClientSecret: pi.ClientSecret,
		Status:       string(pi.Status),
	}, nil
}

func (c *Client) ConfirmPaymentIntent(paymentIntentID string) (*PaymentIntentResult, error) {
	pi, err := paymentintent.Confirm(paymentIntentID, &stripe.PaymentIntentConfirmParams{})
	if err != nil {
		return nil, err
	}

	return &PaymentIntentResult{
		ID:           pi.ID,
		ClientSecret: pi.ClientSecret,
		Status:       string(pi.Status),
	}, nil
}

type RefundResult struct {
	ID     string
	Status string
}

func (c *Client) RefundPayment(paymentIntentID string, amount int64) (*RefundResult, error) {
	params := &stripe.RefundParams{
		PaymentIntent: stripe.String(paymentIntentID),
	}
	if amount > 0 {
		params.Amount = stripe.Int64(amount)
	}

	r, err := refund.New(params)
	if err != nil {
		return nil, err
	}

	return &RefundResult{
		ID:     r.ID,
		Status: string(r.Status),
	}, nil
}

package repository

import (
	"context"
	"fmt"
	"os"
	"time"

	"github.com/jmoiron/sqlx"
	_ "github.com/lib/pq"
	"github.com/ecommerce/user-service/internal/model"
)

type UserRepository interface {
	FindByID(ctx context.Context, id string) (*model.UserProfile, error)
	Update(ctx context.Context, profile *model.UserProfile) error
	List(ctx context.Context, offset, limit int) ([]*model.UserProfile, int64, error)
	FindAddressesByUserID(ctx context.Context, userID string) ([]*model.Address, error)
	CreateAddress(ctx context.Context, address *model.Address) error
	UpdateAddress(ctx context.Context, address *model.Address) error
	DeleteAddress(ctx context.Context, userID, addressID string) error
	UnsetDefaultAddress(ctx context.Context, userID string) error
}

type userRepository struct {
	db *sqlx.DB
}

func NewPostgresDB() (*sqlx.DB, error) {
	dsn := os.Getenv("DATABASE_URL")
	if dsn == "" {
		host := os.Getenv("DB_HOST")
		if host == "" {
			host = "localhost"
		}
		port := os.Getenv("DB_PORT")
		if port == "" {
			port = "5432"
		}
		dbname := os.Getenv("DB_NAME")
		if dbname == "" {
			dbname = "user_db"
		}
		user := os.Getenv("DB_USER")
		if user == "" {
			user = "postgres"
		}
		password := os.Getenv("DB_PASSWORD")
		dsn = fmt.Sprintf("host=%s port=%s dbname=%s user=%s password=%s sslmode=disable", host, port, dbname, user, password)
	}

	db, err := sqlx.Connect("postgres", dsn)
	if err != nil {
		return nil, err
	}

	db.SetMaxOpenConns(25)
	db.SetMaxIdleConns(5)
	db.SetConnMaxLifetime(5 * time.Minute)
	return db, nil
}

func RunMigrations(db *sqlx.DB) error {
	schema := `
	CREATE TABLE IF NOT EXISTS user_profiles (
		id UUID PRIMARY KEY,
		email VARCHAR(255) UNIQUE NOT NULL,
		first_name VARCHAR(100) NOT NULL,
		last_name VARCHAR(100) NOT NULL,
		phone_number VARCHAR(20),
		avatar_url TEXT,
		is_active BOOLEAN NOT NULL DEFAULT true,
		created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
		updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
	);
	CREATE INDEX IF NOT EXISTS idx_user_profiles_email ON user_profiles(email);

	CREATE TABLE IF NOT EXISTS addresses (
		id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
		user_id UUID NOT NULL REFERENCES user_profiles(id) ON DELETE CASCADE,
		label VARCHAR(50) NOT NULL,
		street VARCHAR(255) NOT NULL,
		city VARCHAR(100) NOT NULL,
		state VARCHAR(100) NOT NULL,
		country VARCHAR(100) NOT NULL,
		postal_code VARCHAR(20) NOT NULL,
		is_default BOOLEAN NOT NULL DEFAULT false,
		created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
		updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
	);
	CREATE INDEX IF NOT EXISTS idx_addresses_user_id ON addresses(user_id);
	`
	_, err := db.Exec(schema)
	return err
}

func NewUserRepository(db *sqlx.DB) UserRepository {
	return &userRepository{db: db}
}

func (r *userRepository) FindByID(ctx context.Context, id string) (*model.UserProfile, error) {
	var profile model.UserProfile
	err := r.db.GetContext(ctx, &profile, `SELECT * FROM user_profiles WHERE id = $1`, id)
	if err != nil {
		return nil, err
	}
	return &profile, nil
}

func (r *userRepository) Update(ctx context.Context, profile *model.UserProfile) error {
	_, err := r.db.ExecContext(ctx,
		`UPDATE user_profiles SET first_name=$1, last_name=$2, phone_number=$3, avatar_url=$4, updated_at=$5 WHERE id=$6`,
		profile.FirstName, profile.LastName, profile.PhoneNumber, profile.AvatarURL, profile.UpdatedAt, profile.ID)
	return err
}

func (r *userRepository) List(ctx context.Context, offset, limit int) ([]*model.UserProfile, int64, error) {
	var profiles []*model.UserProfile
	var total int64
	if err := r.db.QueryRowContext(ctx, "SELECT COUNT(*) FROM user_profiles").Scan(&total); err != nil {
		return nil, 0, err
	}
	if err := r.db.SelectContext(ctx, &profiles, `SELECT * FROM user_profiles ORDER BY created_at DESC LIMIT $1 OFFSET $2`, limit, offset); err != nil {
		return nil, 0, err
	}
	return profiles, total, nil
}

func (r *userRepository) FindAddressesByUserID(ctx context.Context, userID string) ([]*model.Address, error) {
	var addresses []*model.Address
	err := r.db.SelectContext(ctx, &addresses, `SELECT * FROM addresses WHERE user_id = $1 ORDER BY is_default DESC, created_at DESC`, userID)
	return addresses, err
}

func (r *userRepository) CreateAddress(ctx context.Context, address *model.Address) error {
	_, err := r.db.ExecContext(ctx,
		`INSERT INTO addresses (id, user_id, label, street, city, state, country, postal_code, is_default, created_at, updated_at) VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11)`,
		address.ID, address.UserID, address.Label, address.Street, address.City, address.State, address.Country, address.PostalCode, address.IsDefault, address.CreatedAt, address.UpdatedAt)
	return err
}

func (r *userRepository) UpdateAddress(ctx context.Context, address *model.Address) error {
	_, err := r.db.ExecContext(ctx,
		`UPDATE addresses SET label=$1, street=$2, city=$3, state=$4, country=$5, postal_code=$6, is_default=$7, updated_at=$8 WHERE id=$9 AND user_id=$10`,
		address.Label, address.Street, address.City, address.State, address.Country, address.PostalCode, address.IsDefault, address.UpdatedAt, address.ID, address.UserID)
	return err
}

func (r *userRepository) DeleteAddress(ctx context.Context, userID, addressID string) error {
	_, err := r.db.ExecContext(ctx, `DELETE FROM addresses WHERE id=$1 AND user_id=$2`, addressID, userID)
	return err
}

func (r *userRepository) UnsetDefaultAddress(ctx context.Context, userID string) error {
	_, err := r.db.ExecContext(ctx, `UPDATE addresses SET is_default=false WHERE user_id=$1`, userID)
	return err
}

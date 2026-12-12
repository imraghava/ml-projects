"""Request and response models. Invalid input is rejected with a clear 422, never scored."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class LoanApplication(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "examples": [
                {
                    "loan_id": "L-1001",
                    "loan_amount": 25000,
                    "outstanding_balance": 18400,
                    "interest_rate": 0.14,
                    "term_months": 48,
                    "annual_income": 62000,
                    "debt_to_income": 0.41,
                    "credit_score": 640,
                    "employment_years": 3.5,
                    "missed_payments_12m": 2,
                    "days_past_due": 45,
                    "collateral_value": 0,
                    "num_open_accounts": 4,
                    "months_on_book": 14,
                    "loan_type": "personal",
                    "employment_type": "salaried",
                    "region": "south",
                    "channel": "online",
                }
            ]
        },
    )

    loan_id: str = Field(min_length=1, max_length=64)
    loan_amount: float = Field(gt=0, le=1_000_000)
    outstanding_balance: float = Field(ge=0, le=1_000_000)
    interest_rate: float = Field(ge=0, le=1, description="annual rate as a fraction, e.g. 0.14")
    term_months: int = Field(ge=1, le=480)
    annual_income: float = Field(ge=0, le=10_000_000)
    debt_to_income: float = Field(ge=0, le=5)
    credit_score: float = Field(ge=300, le=850)
    employment_years: float = Field(ge=0, le=60)
    missed_payments_12m: int = Field(ge=0, le=12)
    days_past_due: float = Field(ge=0, le=3650)
    collateral_value: float = Field(ge=0, le=10_000_000)
    num_open_accounts: int = Field(ge=0, le=100)
    months_on_book: int = Field(ge=0, le=480)
    loan_type: Literal["personal", "auto", "home_improvement", "education", "business"]
    employment_type: Literal["salaried", "self_employed", "contract", "unemployed"]
    region: Literal["north", "south", "east", "west", "central"]
    channel: Literal["branch", "online", "broker"]

    @model_validator(mode="after")
    def _consistent(self) -> LoanApplication:
        if self.months_on_book > self.term_months:
            raise ValueError("months_on_book cannot exceed term_months")
        if self.outstanding_balance > self.loan_amount * 1.5:
            raise ValueError("outstanding_balance is implausibly larger than loan_amount")
        return self


class ActionValue(BaseModel):
    action: str
    expected_net_value: float


class Prediction(BaseModel):
    loan_id: str
    p_default: float
    risk_band: Literal["low", "medium", "high"]
    recommended_action: str
    expected_values: list[ActionValue]
    model_version: str


class BatchRequest(BaseModel):
    loans: list[LoanApplication] = Field(min_length=1, max_length=1000)


class BatchResponse(BaseModel):
    predictions: list[Prediction]
    model_version: str

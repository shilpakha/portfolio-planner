from decimal import Decimal
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from .engines import project_goal, project_retirement
from .recommendations import AllocationWeights, generate_recommendation_weights


class GoalProjectionView(APIView):
    authentication_classes = []  # Open to everyone, so an expired sign-in must not block it.
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        data = request.data
        try:
            projection = project_goal(
                current_amount=Decimal(str(data.get("current_amount", "0.00"))),
                monthly_contribution=Decimal(str(data.get("monthly_contribution", "0.00"))),
                target_amount=Decimal(str(data["target_amount"])),
                annual_return_pct=Decimal(str(data.get("annual_return_pct", "10.00"))),
                years_to_goal=int(data["years_to_goal"]),
            )
        except (KeyError, ValueError, TypeError) as exc:
            return Response({"detail": f"Invalid input: {exc}"}, status=status.HTTP_400_BAD_REQUEST)

        return Response(
            {
                "projected_corpus": str(projection.projected_corpus),
                "target_amount": str(projection.target_amount),
                "shortfall_or_surplus": str(projection.shortfall_or_surplus),
                "required_monthly_sip": str(projection.required_monthly_sip),
                "on_track": projection.on_track,
            },
            status=status.HTTP_200_OK,
        )


class RetirementProjectionView(APIView):
    authentication_classes = []  # Open to everyone, so an expired sign-in must not block it.
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        data = request.data
        try:
            projection = project_retirement(
                current_age=int(data["current_age"]),
                retirement_age=int(data["retirement_age"]),
                retirement_horizon_years=int(data.get("retirement_horizon_years", 25)),
                current_savings=Decimal(str(data.get("current_savings", "0.00"))),
                monthly_investment=Decimal(str(data.get("monthly_investment", "0.00"))),
                annual_return_pct=Decimal(str(data.get("annual_return_pct", "11.00"))),
                desired_monthly_retirement_expense_today=Decimal(
                    str(data["desired_monthly_retirement_expense_today"])
                ),
                inflation_pct=Decimal(str(data.get("inflation_pct", "6.00"))),
            )
        except (KeyError, ValueError, TypeError) as exc:
            return Response({"detail": f"Invalid input: {exc}"}, status=status.HTTP_400_BAD_REQUEST)

        return Response(
            {
                "years_to_retirement": projection.years_to_retirement,
                "projected_corpus_at_retirement": str(projection.projected_corpus_at_retirement),
                "estimated_corpus_needed": str(projection.estimated_corpus_needed),
                "corpus_gap_or_surplus": str(projection.corpus_gap_or_surplus),
                "estimated_monthly_income_in_retirement": str(
                    projection.estimated_monthly_income_in_retirement
                ),
            },
            status=status.HTTP_200_OK,
        )


class RecommendationPreviewView(APIView):
    authentication_classes = []  # Open to everyone, so an expired sign-in must not block it.
    permission_classes = [permissions.AllowAny]

    def _parse_weights(self, raw):
        if not raw:
            return None
        return AllocationWeights(
            equity=Decimal(str(raw.get("equity", "0.00"))),
            mutual_fund=Decimal(str(raw.get("mutual_fund", "0.00"))),
            debt=Decimal(str(raw.get("debt", "0.00"))),
            cash=Decimal(str(raw.get("cash", "0.00"))),
        )

    def post(self, request):
        data = request.data
        try:
            weights = generate_recommendation_weights(
                tier=str(data["tier"]),
                risk_score=int(data.get("risk_score", 3)),
                custom_weights=self._parse_weights(data.get("custom_weights")),
                locked_weights=self._parse_weights(data.get("locked_weights")),
            )
        except (KeyError, ValueError, TypeError) as exc:
            return Response({"detail": f"Invalid recommendation request: {exc}"}, status=status.HTTP_400_BAD_REQUEST)

        return Response(
            {
                "tier": str(data["tier"]),
                "weights": {k: str(v) for k, v in weights.as_dict().items()},
            },
            status=status.HTTP_200_OK,
        )
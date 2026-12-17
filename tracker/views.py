import cv2
import numpy as np
import json
import os

from django.conf import settings
from django.http import JsonResponse
from django.contrib.auth import login
from .models import FaceProfile
from django.utils.http import url_has_allowed_host_and_scheme
from django.http import JsonResponse
from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.contrib import messages
from django.db.models import Sum
from django.utils import timezone
from datetime import date
from decimal import Decimal, InvalidOperation

from .models import Expense, Budget, FaceProfile


def predict_category(description):
    text = description.lower()

    categories = {
        "Food": ["food", "pizza", "cake", "hotel",
                 "restaurant", "grocery"],
        "Travel": ["bus", "train", "petrol",
                   "uber", "flight"],
        "Shopping": ["clothes", "dress", "shopping",
                     "shoes", "amazon", "earring"],
        "Bills": ["electricity", "water",
                  "recharge", "internet"],
        "Entertainment": ["movie", "game", "netflix"]
    }

    for category, keywords in categories.items():
        if any(word in text for word in keywords):
            return category

    return "Others"


def register_view(request):
    if request.user.is_authenticated:
        return redirect("dashboard")

    if request.method == "POST":
        form = UserCreationForm(request.POST)

        if form.is_valid():
            user = form.save()
            login(request, user, backend="django.contrib.auth.backends.ModelBackend")
            messages.success(request, "Account created successfully!")

            return redirect("face_register")
    else:
        form = UserCreationForm()

    return render(request, "tracker/register.html", {
        "form": form
    })



def login_view(request):

    if request.user.is_authenticated:
        next_url = request.GET.get("next")
        if next_url and url_has_allowed_host_and_scheme(
            next_url, allowed_hosts={request.get_host()}
        ):
            return redirect(next_url)
        return redirect("dashboard")

    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")

        user = authenticate(
            request,
            username=username,
            password=password,
            backend="django.contrib.auth.backends.ModelBackend"
        )

        if user is not None:
            login(request, user)

            next_url = request.POST.get("next")

            if next_url and url_has_allowed_host_and_scheme(
                next_url, allowed_hosts={request.get_host()}
            ):
                return redirect(next_url)

            return redirect("dashboard")

        messages.error(request, "Invalid username or password.")

    return render(request, "tracker/login.html")


   


def logout_view(request):
    logout(request)
    return redirect("login")


@login_required
def dashboard(request):
    today = timezone.localdate()
    month_start = today.replace(day=1)

    budget = Budget.objects.filter(
        user=request.user,
        month_start=month_start
    ).first()

    if request.method == "POST":
        action = request.POST.get("action")

        if action == "budget":
            try:
                limit = Decimal(request.POST.get("monthly_limit", "0"))

                if limit <= 0:
                    raise InvalidOperation

                Budget.objects.update_or_create(
                    user=request.user,
                    month_start=month_start,
                    defaults={"monthly_limit": limit}
                )

                messages.success(request, "Monthly budget saved!")

            except (InvalidOperation, TypeError, ValueError):
                messages.error(request, "Enter a valid positive budget.")

            return redirect("dashboard")

        elif action == "expense":
            description = request.POST.get("description", "").strip()

            try:
                amount = Decimal(request.POST.get("amount", "0"))

                if not description or amount <= 0:
                    raise InvalidOperation

                if budget is None:
                    messages.error(
                        request,
                        "Please set your monthly budget first."
                    )

                else:
                    spent = Expense.objects.filter(
                        user=request.user,
                        date__year=today.year,
                        date__month=today.month
                    ).aggregate(total=Sum("amount"))["total"] or Decimal("0")

                    if spent + amount > budget.monthly_limit:
                        messages.error(
                            request,
                            "This expense exceeds your monthly budget!"
                        )
                    else:
                        Expense.objects.create(
                            user=request.user,
                            description=description,
                            amount=amount,
                            category=predict_category(description)
                        )
                        messages.success(request, "Expense added successfully!")

            except (InvalidOperation, TypeError, ValueError):
                messages.error(request, "Enter a valid amount and description.")

            return redirect("dashboard")

    expenses = Expense.objects.filter(
        user=request.user
    ).order_by("-date", "-id")

    monthly_expenses = expenses.filter(
        date__year=today.year,
        date__month=today.month
    )

    total = monthly_expenses.aggregate(
        total=Sum("amount")
    )["total"] or Decimal("0")

    remaining = (
        budget.monthly_limit - total
        if budget else None
    )
    budget_percent = (
    min(int(total / budget.monthly_limit * 100), 100)
    if budget and budget.monthly_limit > 0
    else 0
)

    return render(request, "tracker/dashboard.html", {
        "budget_percent": budget_percent,
        "expenses": expenses,
        "total": total,
        "budget": budget,
        "remaining": remaining,
        "today": today,
    })
    
    

@login_required
def face_register_view(request):

    if request.method == "GET":
        return render(request, "tracker/face_register.html")

    if request.method != "POST":
        return JsonResponse(
            {"error": "Invalid request method."},
            status=405
        )

    samples = request.FILES.getlist("samples")

    if len(samples) < 10:
        return JsonResponse({
            "error": "Please capture at least 10 face samples."
        }, status=400)

    face_cascade = cv2.CascadeClassifier(
        cv2.data.haarcascades +
        "haarcascade_frontalface_default.xml"
    )

    saved_samples = []

    for uploaded_file in samples[:30]:

        image_bytes = uploaded_file.read()

        image_array = np.frombuffer(
            image_bytes,
            dtype=np.uint8
        )

        frame = cv2.imdecode(
            image_array,
            cv2.IMREAD_COLOR
        )

        if frame is None:
            continue

        gray = cv2.cvtColor(
            frame,
            cv2.COLOR_BGR2GRAY
        )

        faces = face_cascade.detectMultiScale(
            gray,
            scaleFactor=1.1,
            minNeighbors=5,
            minSize=(80, 80)
        )

        if len(faces) == 0:
            continue

        x, y, w, h = max(
            faces,
            key=lambda face: face[2] * face[3]
        )

        face = gray[y:y+h, x:x+w]

        face = cv2.resize(face, (100, 100))

        saved_samples.append(face.tolist())

    if len(saved_samples) < 10:
        return JsonResponse({
            "error": "Not enough clear face samples. Please try again."
        }, status=400)

    FaceProfile.objects.update_or_create(
        user=request.user,
        defaults={
            "face_encoding": json.dumps(saved_samples)
        }
    )

    return JsonResponse({
        "message": "Face registration successful!",
        "samples": len(saved_samples)
    })


def face_login_view(request):

    if request.method != "POST":
        return JsonResponse(
            {"error": "Invalid request method."},
            status=405
        )

    uploaded_image = request.FILES.get("face_image")

    if not uploaded_image:
        return JsonResponse(
            {"error": "No face image received."},
            status=400
        )

    image_bytes = uploaded_image.read()

    image_array = np.frombuffer(
        image_bytes,
        dtype=np.uint8
    )

    frame = cv2.imdecode(
        image_array,
        cv2.IMREAD_COLOR
    )

    if frame is None:
        return JsonResponse(
            {"error": "Invalid image."},
            status=400
        )

    gray = cv2.cvtColor(
        frame,
        cv2.COLOR_BGR2GRAY
    )

    cascade = cv2.CascadeClassifier(
        cv2.data.haarcascades +
        "haarcascade_frontalface_default.xml"
    )

    faces = cascade.detectMultiScale(
        gray,
        scaleFactor=1.1,
        minNeighbors=5,
        minSize=(80, 80)
    )

    if len(faces) == 0:
        return JsonResponse(
            {"error": "No face detected."},
            status=400
        )

    x, y, w, h = max(
        faces,
        key=lambda face: face[2] * face[3]
    )

    face = cv2.resize(
        gray[y:y+h, x:x+w],
        (100, 100)
    )

    profiles = FaceProfile.objects.select_related(
        "user"
    ).all()

    training_faces = []
    training_labels = []
    registered_profiles = []

    for profile in profiles:

        try:
            samples = json.loads(profile.face_encoding)
        except (ValueError, TypeError):
            continue

        valid_samples = []

        for sample in samples:
            sample_array = np.array(
                sample,
                dtype=np.uint8
            )

            if sample_array.shape == (100, 100):
                valid_samples.append(sample_array)

        if not valid_samples:
            continue

        label = len(registered_profiles)

        registered_profiles.append(profile)

        for sample in valid_samples:
            training_faces.append(sample)
            training_labels.append(label)

    if not training_faces:
        return JsonResponse(
            {"error": "No registered faces found. Register your face first."},
            status=404
        )

    recognizer = cv2.face.LBPHFaceRecognizer_create()

    recognizer.train(
        training_faces,
        np.array(training_labels, dtype=np.int32)
    )

    label, confidence = recognizer.predict(face)
    print("Predicted Label:", label)
    print("Face Confidence:", confidence)
    if confidence > 80:
        return JsonResponse(
            {"error": "Face not recognized. Please try again."},
            status=401
        )

    if label < 0 or label >= len(registered_profiles):
        return JsonResponse(
            {"error": "User profile not found."},
            status=404
        )

    profile = registered_profiles[label]

    login(
        request,
        profile.user,
        backend="django.contrib.auth.backends.ModelBackend"
    )

    return JsonResponse({
        "message": "Face login successful!",
        "redirect": "/"
    })

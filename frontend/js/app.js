const API = "http://127.0.0.1:8000";

/* =========================
   REGISTER DONOR
========================= */
document.addEventListener("DOMContentLoaded", () => {

    const registerForm = document.getElementById("registerForm");

    if (registerForm) {
        registerForm.addEventListener("submit", async (e) => {
            e.preventDefault();

            const data = {
                name: document.getElementById("name").value,
                email: document.getElementById("email").value,
                phone_number: document.getElementById("phone").value,
                blood_type: document.getElementById("blood_type").value,
                age: Number(document.getElementById("age").value),
                state: document.getElementById("state").value,
                district: document.getElementById("district").value,
                health_status: document.getElementById("health_status").value,
                smoker: document.getElementById("smoker").value,
                last_donate_date: document.getElementById("last_donate_date").value,
                contact_visibility: document.getElementById("contact_visibility").value
            };

            console.log("📤 Registering donor:", data);

            try {
                const res = await fetch(`${API}/register-donor`, {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify(data)
                });

                const result = await res.json();
                document.getElementById("registerResult").innerText =
                    result.message || result.error || "Done";

            } catch (err) {
                console.error("❌ Registration failed:", err);
            }
        });
    }

    /* =========================
       RECOMMEND DONORS
    ========================= */
    const recommendForm = document.getElementById("recommendForm");

    if (recommendForm) {
        recommendForm.addEventListener("submit", async (e) => {
            e.preventDefault();

            const data = {
                blood_type: document.getElementById("req_blood").value,
                state: document.getElementById("req_state").value,
                district: document.getElementById("req_district").value
            };

            const res = await fetch(`${API}/recommend-donors`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify(data)
            });

            const donors = await res.json();
            const donorList = document.getElementById("donorList");
            donorList.innerHTML = "";

            donors.forEach(d => {
                const li = document.createElement("li");
                li.innerHTML = `
                    <b>${d.name}</b> (${d.blood_type})
                    | Score: ${d.score}
                    ${d.contact_visibility === "public"
                        ? "| " + d.phone_number
                        : `<button onclick="requestDonation(${d.id})">Request</button>`
                    }
                `;
                donorList.appendChild(li);
            });
        });
    }
});

/* =========================
   REQUEST DONATION
========================= */
async function requestDonation(id) {
    const name = prompt("Your name:");
    const phone = prompt("Your contact:");

    await fetch(`${API}/request-donation`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
            donor_id: id,
            requester_name: name,
            requester_contact: phone
        })
    });

    alert("Request sent");
}


/* =========================
   ML ELIGIBILITY PREDICTION (ADDED)
========================= */

async function checkEligibility() {

    const data = {
        age: Number(document.getElementById("pred_age").value),
        health_status: document.getElementById("pred_health").value,
        smoker: document.getElementById("pred_smoker").value,
        last_donate_date: document.getElementById("pred_last_date").value
    };

    try {
        const res = await fetch(`${API}/predict-eligibility`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(data)
        });

        const result = await res.json();

        document.getElementById("predictionResult").innerText =
            `${result.message} (Confidence: ${result.confidence}%)`;

    } catch (err) {
        console.error("❌ Prediction failed:", err);
    }
}

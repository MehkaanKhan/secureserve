// k6 load test: many users ask questions at the same time.
// How to run it: see loadtest/README.md.
import http from "k6/http";
import { check, sleep } from "k6";

const BASE_URL = __ENV.BASE_URL || "http://localhost:8080";
// Highest number of users at the same time.
const USERS = Number(__ENV.USERS || 50);

export const options = {
  stages: [
    { duration: "30s", target: USERS }, // more and more users
    { duration: "3m", target: USERS }, // hold, so the HPA has time to add Pods
    { duration: "30s", target: 0 }, // users leave
  ],
  // k6 reports a failed test if one of these is not met.
  thresholds: {
    http_req_failed: ["rate<0.01"], // less than 1% errors
    http_req_duration: ["p(95)<1000"], // 95% of answers within 1 second
  },
};

const QUESTIONS = [
  "When do the final exams start?",
  "How many books can I borrow from the library?",
  "How do I reset my university password?",
  "What happens if I arrive late to an exam?",
];

// Every user repeats this function until the test ends.
export default function () {
  const question = QUESTIONS[Math.floor(Math.random() * QUESTIONS.length)];
  const res = http.post(`${BASE_URL}/ask`, JSON.stringify({ question }), {
    headers: { "Content-Type": "application/json" },
  });
  check(res, {
    "status is 200": (r) => r.status === 200,
    "has an answer": (r) => r.status === 200 && r.json("answer") !== "",
  });
  sleep(0.1);
}

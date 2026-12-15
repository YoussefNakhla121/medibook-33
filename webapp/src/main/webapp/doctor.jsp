<%@ page contentType="text/html; charset=UTF-8" pageEncoding="UTF-8" %>
<%@ page import="com.google.gson.JsonArray" %>
<%@ page import="com.google.gson.JsonElement" %>
<%@ page import="com.google.gson.JsonObject" %>
<%
    String pageTitle = "Doctor dashboard";
%>
<%@ include file="/WEB-INF/jspf/header.jspf" %>
<%
    JsonArray doctors = (JsonArray) request.getAttribute("doctors");
    JsonArray appointments = (JsonArray) request.getAttribute("appointments");
    String selectedDoctorId = (String) request.getAttribute("selectedDoctorId");
    String selectedDate = (String) request.getAttribute("selectedDate");
    String completedId = request.getParameter("completed");
    String notification = request.getParameter("notification");
    if (selectedDoctorId == null) {
        selectedDoctorId = "";
    }
    if (selectedDate == null) {
        selectedDate = "";
    }
%>
<h1>Doctor dashboard</h1>
<p class="muted">Pick a doctor and a date to see that day's appointments and mark visits completed.</p>

<% if (completedId != null) { %>
    <div class="ok">
        Appointment #<%= Html.escape(completedId) %> is marked COMPLETED and the visit now counts
        towards the patient's loyalty discount.
        <% if ("failed".equals(notification)) { %>
            <span class="muted">The completion message could not be sent.</span>
        <% } %>
    </div>
<% } %>

<div class="card">
    <form method="get" action="<%= contextPath %>/doctor">
        <label for="doctor_id">Doctor</label>
        <select id="doctor_id" name="doctor_id" required>
            <option value="">Pick a doctor</option>
            <% if (doctors != null) {
                   for (JsonElement element : doctors) {
                       JsonObject doctor = element.getAsJsonObject();
                       String id = doctor.get("doctor_id").getAsString();
            %>
                <option value="<%= id %>" <%= id.equals(selectedDoctorId) ? "selected" : "" %>><%= Html.escape(doctor.get("name").getAsString()) %> &middot; <%= Html.escape(doctor.get("specialty").getAsString()) %></option>
            <%     }
               } %>
        </select>

        <label for="date">Date</label>
        <input type="date" id="date" name="date" value="<%= Html.escape(selectedDate) %>">

        <p><button class="btn" type="submit">Show appointments</button></p>
    </form>
</div>

<% if (!selectedDoctorId.isEmpty()) { %>
<div class="card">
    <h2 style="margin-top:0">
        Appointments
        <% if (!selectedDate.isEmpty()) { %>on <%= Html.escape(selectedDate) %><% } %>
    </h2>
    <% if (appointments == null || appointments.size() == 0) { %>
        <p class="muted">No appointments for this doctor<%= selectedDate.isEmpty() ? "" : " on that date" %>.</p>
    <% } else { %>
    <table>
        <thead>
        <tr>
            <th>#</th>
            <th>Date</th>
            <th>Time</th>
            <th>Patient</th>
            <th>Reason</th>
            <th>Status</th>
            <th></th>
        </tr>
        </thead>
        <tbody>
        <% for (JsonElement element : appointments) {
               JsonObject appointment = element.getAsJsonObject();
               String appointmentId = appointment.get("appointment_id").getAsString();
               String status = appointment.get("status").getAsString();
               JsonObject slot = appointment.has("slot") && !appointment.get("slot").isJsonNull()
                       ? appointment.getAsJsonObject("slot") : null;
               String rowPatientName = appointment.has("patient_name") && !appointment.get("patient_name").isJsonNull()
                       ? appointment.get("patient_name").getAsString() : "";
               String reason = appointment.has("reason") && !appointment.get("reason").isJsonNull()
                       ? appointment.get("reason").getAsString() : "";
               boolean confirmed = "CONFIRMED".equals(status);
               String badgeClass = confirmed ? "badge"
                       : ("CANCELLED".equals(status) ? "badge warn" : "badge done");
        %>
        <tr>
            <td><%= Html.escape(appointmentId) %></td>
            <td class="nowrap"><%= slot != null ? Html.escape(slot.get("slot_date").getAsString()) : "&mdash;" %></td>
            <td><%= slot != null ? Html.escape(slot.get("start_time").getAsString()) : "&mdash;" %></td>
            <td><strong><%= Html.escape(rowPatientName) %></strong></td>
            <td><%= Html.escape(reason) %></td>
            <td><span class="<%= badgeClass %>"><%= Html.escape(status) %></span></td>
            <td class="actions">
                <% if (confirmed) { %>
                <form method="post" action="<%= contextPath %>/complete" style="display:inline">
                    <input type="hidden" name="appointment_id" value="<%= Html.escape(appointmentId) %>">
                    <input type="hidden" name="doctor_id" value="<%= Html.escape(selectedDoctorId) %>">
                    <input type="hidden" name="date" value="<%= Html.escape(selectedDate) %>">
                    <button class="btn small" type="submit">Mark completed</button>
                </form>
                <% } else { %>
                    <span class="muted">&mdash;</span>
                <% } %>
            </td>
        </tr>
        <% } %>
        </tbody>
    </table>
    <% } %>
</div>
<% } %>
<%@ include file="/WEB-INF/jspf/footer.jspf" %>

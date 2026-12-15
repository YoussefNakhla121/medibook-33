<%@ page contentType="text/html; charset=UTF-8" pageEncoding="UTF-8" %>
<%@ page import="com.google.gson.JsonArray" %>
<%@ page import="com.google.gson.JsonElement" %>
<%@ page import="com.google.gson.JsonObject" %>
<%@ page import="eg.edu.medibook.config.AppConfig" %>
<%
    String pageTitle = "My appointments";
%>
<%@ include file="/WEB-INF/jspf/header.jspf" %>
<%
    JsonArray appointments = (JsonArray) request.getAttribute("appointments");
    JsonObject patient = (JsonObject) request.getAttribute("patient");
    if (appointments == null) {
        // Opened directly rather than through MyAppointmentsServlet.
        response.sendRedirect(contextPath + "/my-appointments");
        return;
    }
    int visits = patient != null && patient.has("completed_visits")
            ? patient.get("completed_visits").getAsInt() : 0;
    int threshold = AppConfig.loyaltyThreshold();
    String cancelledId = request.getParameter("cancelled");
    String rescheduledId = request.getParameter("rescheduled");
    String notification = request.getParameter("notification");
%>
<h1>My appointments</h1>

<% if (cancelledId != null) { %>
    <div class="ok">
        Appointment #<%= Html.escape(cancelledId) %> is cancelled and its slot is free again.
        <% if ("failed".equals(notification)) { %>
            <span class="muted">The confirmation message could not be sent, but the cancellation went through.</span>
        <% } %>
    </div>
<% } %>
<% if (rescheduledId != null) { %>
    <div class="ok">Appointment #<%= Html.escape(rescheduledId) %> was moved to the new slot.</div>
<% } %>

<div class="card">
    <p class="muted" style="margin:0">
        Signed in as <strong><%= Html.escape(patient != null ? patient.get("name").getAsString() : "") %></strong>
        &middot; completed visits: <strong><%= visits %></strong>
        <% if (visits >= threshold) { %>
            &middot; <span class="badge">10% loyalty discount active</span>
        <% } else { %>
            &middot; <span class="muted"><%= threshold - visits %> more completed visit<%= (threshold - visits) == 1 ? "" : "s" %> for the 10% loyalty discount</span>
        <% } %>
    </p>
</div>

<div class="card">
    <h2 style="margin-top:0">All my bookings</h2>
    <% if (appointments.size() == 0) { %>
        <p class="muted">You have no appointments yet.
            <a href="<%= contextPath %>/doctors">Find a doctor</a>.</p>
    <% } else { %>
    <table>
        <thead>
        <tr>
            <th>#</th>
            <th>Doctor</th>
            <th>Date</th>
            <th>Time</th>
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
               JsonObject doctor = appointment.has("doctor") && !appointment.get("doctor").isJsonNull()
                       ? appointment.getAsJsonObject("doctor") : null;
               JsonObject slot = appointment.has("slot") && !appointment.get("slot").isJsonNull()
                       ? appointment.getAsJsonObject("slot") : null;
               String reason = appointment.has("reason") && !appointment.get("reason").isJsonNull()
                       ? appointment.get("reason").getAsString() : "";
               boolean confirmed = "CONFIRMED".equals(status);
               String badgeClass = confirmed ? "badge"
                       : ("CANCELLED".equals(status) ? "badge warn" : "badge done");
        %>
        <tr>
            <td><%= Html.escape(appointmentId) %></td>
            <td>
                <% if (doctor != null) { %>
                    <strong><%= Html.escape(doctor.get("name").getAsString()) %></strong>
                    <span class="muted nowrap">room <%= Html.escape(doctor.get("room").getAsString()) %></span>
                <% } else { %>
                    <span class="muted">doctor unavailable</span>
                <% } %>
            </td>
            <td class="nowrap"><%= slot != null ? Html.escape(slot.get("slot_date").getAsString()) : "&mdash;" %></td>
            <td><%= slot != null ? Html.escape(slot.get("start_time").getAsString()) : "&mdash;" %></td>
            <td><%= Html.escape(reason) %></td>
            <td>
                <span class="<%= badgeClass %>"><%= Html.escape(status) %></span>
            </td>
            <td class="actions">
                <% if (confirmed) { %>
                <form method="post" action="<%= contextPath %>/cancel" style="display:inline"
                      onsubmit="return confirm('Cancel appointment <%= Html.escape(appointmentId) %>?');">
                    <input type="hidden" name="appointment_id" value="<%= Html.escape(appointmentId) %>">
                    <button class="btn small ghost" type="submit">Cancel</button>
                </form>
                <a class="btn small ghost" href="<%= contextPath %>/reschedule?appointment_id=<%= Html.escape(appointmentId) %>">Reschedule</a>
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

<p><a class="btn" href="<%= contextPath %>/doctors">Book another appointment</a></p>
<%@ include file="/WEB-INF/jspf/footer.jspf" %>

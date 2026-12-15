<%@ page contentType="text/html; charset=UTF-8" pageEncoding="UTF-8" %>
<%@ page import="com.google.gson.JsonObject" %>
<%@ page import="eg.edu.medibook.util.Money" %>
<%
    String pageTitle = "Booking confirmed";
%>
<%@ include file="/WEB-INF/jspf/header.jspf" %>
<%
    JsonObject booking = (JsonObject) request.getAttribute("booking");
    if (booking == null) {
        response.sendRedirect(contextPath + "/doctors");
        return;
    }
    JsonObject doctor = booking.getAsJsonObject("doctor");
    JsonObject slot = booking.getAsJsonObject("slot");
    JsonObject invoice = booking.getAsJsonObject("invoice");
    boolean notified = "SENT".equals(booking.get("notification").getAsString());
%>
<h1>Appointment #<%= booking.get("appointment_id").getAsString() %></h1>

<div class="ok">
    Your appointment is booked. The clinic has your slot reserved.
</div>

<div class="card">
    <table>
        <tbody>
        <tr>
            <th>Doctor</th>
            <td><%= Html.escape(doctor.get("name").getAsString()) %></td>
        </tr>
        <tr>
            <th>Room</th>
            <td><%= Html.escape(doctor.get("room").getAsString()) %></td>
        </tr>
        <tr>
            <th>Date</th>
            <td><%= Html.escape(slot.get("slot_date").getAsString()) %></td>
        </tr>
        <tr>
            <th>Time</th>
            <td><%= Html.escape(slot.get("start_time").getAsString()) %></td>
        </tr>
        <tr>
            <th>Status</th>
            <td><span class="badge"><%= Html.escape(booking.get("status").getAsString()) %></span></td>
        </tr>
        <tr class="total-row">
            <th>Total to pay</th>
            <td class="num"><%= Money.format(invoice, "total") %></td>
        </tr>
        <tr>
            <th>Confirmation message</th>
            <td>
                <% if (notified) { %>
                    <span class="badge">SENT</span> <span class="muted">email and SMS logged</span>
                <% } else { %>
                    <span class="badge warn">FAILED</span>
                    <span class="muted">the appointment is booked, but the notification could not be sent</span>
                <% } %>
            </td>
        </tr>
        </tbody>
    </table>
</div>

<p><a class="btn" href="<%= contextPath %>/my-appointments">My appointments</a>
   <a class="btn ghost" href="<%= contextPath %>/doctors">Book another appointment</a></p>
<%@ include file="/WEB-INF/jspf/footer.jspf" %>

$(function () {
    "use strict";

    const role = $("#dashboard").data("role");

    let allLeaves = [];
    let loading = false;
    let mutationInProgress = false;
    let refreshQueued = false;

    const leaveModalElement =
        document.getElementById("leaveModal");

    const decisionModalElement =
        document.getElementById("decisionModal");

    const leaveModal = leaveModalElement
        ? new bootstrap.Modal(leaveModalElement)
        : null;

    const decisionModal = decisionModalElement
        ? new bootstrap.Modal(decisionModalElement)
        : null;


    // Feedback and Error Handling

    function showMessage(message, type = "success") {
        $("#message")
            .removeClass("d-none alert-success alert-danger")
            .addClass("alert-" + type)
            .text(message);
    }

    function getErrorMessage(xhr) {
        const response = xhr.responseJSON || {};

        const errors = Object.values(
            response.errors || {}
        ).join(" ");

        return [
            response.message || "Something went wrong.",
            errors
        ].filter(Boolean).join(" ");
    }

    function showFormError(selector, message) {
        $(selector)
            .removeClass("d-none")
            .text(message);
    }

    function clearFormError(selector) {
        $(selector)
            .addClass("d-none")
            .text("");
    }


    // Reusable Mutation Handler

    function sendMutation(options) {
        if (mutationInProgress) {
            return;
        }

        mutationInProgress = true;

        const button = $(options.button);
        const originalText = button.text();

        button
            .prop("disabled", true)
            .text("Processing...");

        $(".leave-action, #newLeaveButton")
            .prop("disabled", true);

        $.ajax({
            url: options.url,
            method: options.method,
            contentType: "application/json",

            data: options.payload !== undefined
                ? JSON.stringify(options.payload)
                : undefined,

            success: function (response) {
                if (options.modal) {
                    options.modal.hide();
                }

                showMessage(
                    response.message
                    || "Operation successful."
                );

                loadDashboard();
            },

            error: function (xhr) {
                const message = getErrorMessage(xhr);

                if (options.errorSelector) {
                    showFormError(
                        options.errorSelector,
                        message
                    );
                } else {
                    showMessage(message, "danger");
                }
            },

            complete: function () {
                mutationInProgress = false;

                button
                    .prop("disabled", false)
                    .text(originalText);

                $(".leave-action, #newLeaveButton")
                    .prop("disabled", false);
            }
        });
    }


    // Dashboard Summary

    function updateSummary(leaves) {
        $("#summaryTotal").text(leaves.length);

        ["Pending", "Approved", "Rejected"]
            .forEach(function (status) {
                const count = leaves.filter(
                    leave => leave.status === status
                ).length;

                $("#summary" + status).text(count);
            });
    }


    // Employee Filter Options

    function populateEmployeeFilter(leaves) {
        if (role !== "Admin") {
            return;
        }

        const select = $("#employeeFilter");
        const previousValue = select.val();

        const employees = new Map();

        leaves.forEach(function (leave) {
            employees.set(
                String(leave.employee_id),
                leave.employee_name
            );
        });

        select.empty().append(
            $("<option>")
                .val("")
                .text("All employees")
        );

        [...employees.entries()]
            .sort((a, b) => a[1].localeCompare(b[1]))
            .forEach(function ([id, name]) {
                select.append(
                    $("<option>")
                        .val(id)
                        .text(name + " (#" + id + ")")
                );
            });

        if (employees.has(previousValue)) {
            select.val(previousValue);
        }
    }


    // Secure Table Rendering

    function appendCell(row, value) {
        row.append(
            $("<td>").text(value ?? "—")
        );
    }

    function createActionButton(
        label,
        cssClass,
        handler
    ) {
        return $("<button>")
            .attr("type", "button")
            .addClass(
                "btn btn-sm leave-action " + cssClass
            )
            .text(label)
            .prop("disabled", mutationInProgress)
            .on("click", handler);
    }

    function renderLeaves(leaves) {
        const table = $("#leaveTable");

        table.empty();

        $("#emptyMessage").toggleClass(
            "d-none",
            leaves.length !== 0
        );

        $("#resultCount").text(
            "Showing " + leaves.length
            + " of " + allLeaves.length
            + " requests"
        );

        leaves.forEach(function (leave) {
            const row = $("<tr>");

            appendCell(row, leave.id);

            if (role === "Admin") {
                appendCell(row, leave.employee_name);
            }

            appendCell(row, leave.leave_type);
            appendCell(row, leave.start_date);
            appendCell(row, leave.end_date);
            appendCell(row, leave.reason);

            const statusClasses = {
                Pending: "status-pending",
                Approved: "status-approved",
                Rejected: "status-rejected"
            };

            const badge = $("<span>")
                .addClass("status-badge")
                .addClass(
                    statusClasses[leave.status] || ""
                )
                .text(leave.status);

            row.append(
                $("<td>").append(badge)
            );

            appendCell(row, leave.admin_comment);

            const actions = $("<div>")
                .addClass("action-group");

            if (
                role === "Employee"
                && leave.status === "Pending"
            ) {
                actions.append(
                    createActionButton(
                        "Edit",
                        "btn-outline-primary",
                        function () {
                            openEditModal(leave.id);
                        }
                    )
                );

                actions.append(
                    createActionButton(
                        "Cancel",
                        "btn-outline-danger",
                        function () {
                            cancelLeave(leave.id, this);
                        }
                    )
                );
            }

            if (role === "Admin") {
                if (leave.status === "Pending") {
                    actions.append(
                        createActionButton(
                            "Approve",
                            "btn-outline-success",
                            function () {
                                openDecisionModal(
                                    leave,
                                    "Approved"
                                );
                            }
                        )
                    );

                    actions.append(
                        createActionButton(
                            "Reject",
                            "btn-outline-danger",
                            function () {
                                openDecisionModal(
                                    leave,
                                    "Rejected"
                                );
                            }
                        )
                    );
                }

                actions.append(
                    createActionButton(
                        "History",
                        "btn-outline-secondary",
                        function () {
                            $("#filterForm")[0].reset();

                            $("#employeeFilter").val(
                                String(leave.employee_id)
                            );

                            loadDashboard();
                        }
                    )
                );
            }

            if (!actions.children().length) {
                actions.text("—");
            }

            row.append(
                $("<td>").append(actions)
            );

            table.append(row);
        });
    }


    // Filters

    function getFilters() {
        const filters = {};

        const status = $("#statusFilter").val();
        const start = $("#startFilter").val();
        const end = $("#endFilter").val();

        if (status) {
            filters.status = status;
        }

        if (start) {
            filters.start_date = start;
        }

        if (end) {
            filters.end_date = end;
        }

        if (role === "Admin") {
            const employee = $("#employeeFilter").val();

            if (employee) {
                filters.employee_id = employee;
            }
        }

        return filters;
    }


    // Load Dashboard Using AJAX

    function loadDashboard() {
        if (loading) {
            refreshQueued = true;
            return;
        }

        const filters = getFilters();

        if (
            filters.start_date
            && filters.end_date
            && filters.start_date > filters.end_date
        ) {
            showMessage(
                "To Date must be on or after From Date.",
                "danger"
            );

            return;
        }

        loading = true;

        $("#loadingMessage").removeClass("d-none");

        $("#filterButton, #refreshButton, #resetFilterButton")
            .prop("disabled", true);

        function finishLoading() {
            loading = false;

            $("#loadingMessage").addClass("d-none");

            $("#filterButton, #refreshButton, #resetFilterButton")
                .prop("disabled", false);

            if (refreshQueued) {
                refreshQueued = false;
                loadDashboard();
            }
        }

        $.getJSON("/ajax/leaves")

            .done(function (response) {
                allLeaves = response.data;

                updateSummary(allLeaves);
                populateEmployeeFilter(allLeaves);

                if (!Object.keys(filters).length) {
                    renderLeaves(allLeaves);
                    finishLoading();
                    return;
                }

                $.getJSON("/ajax/leaves", filters)

                    .done(function (filteredResponse) {
                        renderLeaves(filteredResponse.data);
                    })

                    .fail(function (xhr) {
                        showMessage(
                            getErrorMessage(xhr),
                            "danger"
                        );
                    })

                    .always(finishLoading);
            })

            .fail(function (xhr) {
                showMessage(
                    getErrorMessage(xhr),
                    "danger"
                );

                finishLoading();
            });
    }


    // Employee: Create Leave

    $("#newLeaveButton").on("click", function () {
        $("#leaveForm")[0].reset();

        $("#leaveId").val("");

        $("#leaveModalTitle").text(
            "Apply for Leave"
        );

        $("#saveLeaveButton").text(
            "Submit Request"
        );

        clearFormError("#leaveFormError");

        leaveModal.show();
    });


    // Employee: Edit Leave

    function openEditModal(leaveId) {
        if (mutationInProgress) {
            return;
        }

        $.getJSON("/ajax/leaves/" + leaveId)

            .done(function (response) {
                const leave = response.data;

                if (leave.status !== "Pending") {
                    showMessage(
                        "Only Pending requests can be edited.",
                        "danger"
                    );

                    loadDashboard();
                    return;
                }

                $("#leaveId").val(leave.id);
                $("#leaveType").val(leave.leave_type);
                $("#startDate").val(leave.start_date);
                $("#endDate").val(leave.end_date);
                $("#reason").val(leave.reason);

                $("#leaveModalTitle").text(
                    "Edit Leave Request"
                );

                $("#saveLeaveButton").text(
                    "Save Changes"
                );

                clearFormError("#leaveFormError");

                leaveModal.show();
            })

            .fail(function (xhr) {
                showMessage(
                    getErrorMessage(xhr),
                    "danger"
                );
            });
    }


    // Employee: Submit Create/Edit Form

    $("#leaveForm").on("submit", function (event) {
        event.preventDefault();

        clearFormError("#leaveFormError");

        const leaveId = $("#leaveId").val();

        const payload = {
            leave_type: $("#leaveType").val(),
            start_date: $("#startDate").val(),
            end_date: $("#endDate").val(),
            reason: $("#reason").val().trim()
        };

        if (payload.start_date > payload.end_date) {
            showFormError(
                "#leaveFormError",
                "End date must be on or after start date."
            );

            return;
        }

        if (!payload.reason) {
            showFormError(
                "#leaveFormError",
                "Please enter a valid reason."
            );

            return;
        }

        sendMutation({
            url: leaveId
                ? "/ajax/leaves/" + leaveId
                : "/ajax/leaves",

            method: leaveId ? "PUT" : "POST",
            payload: payload,
            button: "#saveLeaveButton",
            modal: leaveModal,
            errorSelector: "#leaveFormError"
        });
    });


    // Employee: Cancel Leave

    function cancelLeave(leaveId, button) {
        if (mutationInProgress) {
            return;
        }

        const confirmed = window.confirm(
            "Cancel this leave request? "
            + "This action cannot be undone."
        );

        if (!confirmed) {
            return;
        }

        sendMutation({
            url: "/ajax/leaves/" + leaveId,
            method: "DELETE",
            button: button
        });
    }


    // Admin: Open Decision Modal

    function openDecisionModal(leave, status) {
        $("#decisionForm")[0].reset();

        clearFormError("#decisionFormError");

        $("#decisionLeaveId").val(leave.id);
        $("#decisionStatus").val(status);

        const action = status === "Approved"
            ? "Approve"
            : "Reject";

        $("#decisionModalTitle").text(
            action + " Leave Request"
        );

        $("#decisionDescription").text(
            action + " request #" + leave.id
            + " submitted by "
            + leave.employee_name + "?"
        );

        $("#confirmDecisionButton")
            .removeClass(
                "btn-primary btn-success btn-danger"
            )
            .addClass(
                status === "Approved"
                    ? "btn-success"
                    : "btn-danger"
            )
            .text(action);

        decisionModal.show();
    }


    // Admin: Submit Decision

    $("#decisionForm").on("submit", function (event) {
        event.preventDefault();

        clearFormError("#decisionFormError");

        const leaveId = $("#decisionLeaveId").val();

        sendMutation({
            url: "/ajax/leaves/"
                + leaveId
                + "/decision",

            method: "PATCH",

            payload: {
                status: $("#decisionStatus").val(),
                admin_comment: $("#adminComment").val().trim()
            },

            button: "#confirmDecisionButton",
            modal: decisionModal,
            errorSelector: "#decisionFormError"
        });
    });


    // Filter and Refresh Events

    $("#filterForm").on("submit", function (event) {
        event.preventDefault();
        loadDashboard();
    });

    $("#resetFilterButton").on("click", function () {
        $("#filterForm")[0].reset();
        loadDashboard();
    });

    $("#refreshButton").on("click", loadDashboard);


    // Logout

    $("#logoutButton").on("click", function () {
        const button = $(this);

        button
            .prop("disabled", true)
            .text("Logging out...");

        $.ajax({
            url: "/ajax/logout",
            method: "POST",

            success: function (response) {
                window.location.href = response.redirect;
            },

            error: function (xhr) {
                showMessage(
                    getErrorMessage(xhr),
                    "danger"
                );
            },

            complete: function () {
                button
                    .prop("disabled", false)
                    .text("Logout");
            }
        });
    });


    // Initial Dashboard Load

    loadDashboard();
});
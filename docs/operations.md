# ESET Connect operations

Spec: 126 operations offered + 3 not offered (below). Every generated tool is off by default and needs the explicit-tools header.

## Not offered

- `POST /quarantine-management/v1/quarantined-objects:download`, `:batchDownload`: answer is a binary ZIP of quarantined (possibly malicious) files; a text tool result cannot carry it.
- `POST /business-account/oauth/token`: issues access tokens; the server already signs in with the caller's own credentials.

## Tools returning secrets in plain text

- `eset_installer_management_v1_installers_generate_gpo_sccm_file`: Returns a generated GPO/SCCM file (base64) that deploys the agent and enrolls devices into this tenant.
- `eset_installer_management_v1_installers_create_installer`: Returns the new installer, including its download URL, which installs the agent and enrolls the device into this tenant without further credentials.
- `eset_installer_management_v1_installers_get_installer`: Returns the installer's download URL, which installs the agent and enrolls the device into this tenant without further credentials.
- `eset_mobile_device_management_v1_mobile_devices_batch_ge_3a43d6`: Returns per-device mobile enrollment links; anyone holding a link can finish enrolling a device into this tenant until it expires.

## Operations

| class | method | path | tool |
|---|---|---|---|
| read | GET | /application-control/v1/blocked-executables | eset_application_control_v1_blocked_executables_list_blo_3c067f |
| read | GET | /application-control/v1/blocked-executables/{executableUuid} | eset_application_control_v1_blocked_executables_get_bloc_c48925 |
| high_risk | DELETE | /application-control/v1/blocked-executables/{executableUuid}:unblock | eset_application_control_v1_blocked_executables_unblock__b6ffb8 |
| write | POST | /application-control/v1/blocked-executables:blockHash | eset_application_control_v1_blocked_executables_block_ex_24172f |
| read | GET | /application-management/v1/executables | eset_application_management_v1_executables_list_executables |
| read | GET | /application-management/v1/executables/{executableUuid} | eset_application_management_v1_executables_get_executable |
| write | POST | /application-management/v1/executables/{executableUuid}:block | eset_application_management_v1_executables_block_executable |
| write | POST | /application-management/v1/executables/{executableUuid}:unblock | eset_application_management_v1_executables_unblock_executable |
| write | POST | /asset-management/v1/groups | eset_asset_management_v1_groups_create_group |
| high_risk | DELETE | /asset-management/v1/groups/{groupUuid} | eset_asset_management_v1_groups_delete_group |
| write | POST | /asset-management/v1/groups/{groupUuid}:move | eset_asset_management_v1_groups_move_group |
| write | POST | /asset-management/v1/groups/{groupUuid}:rename | eset_asset_management_v1_groups_rename_group |
| restricted_read | GET | /automation/v1/device_tasks | eset_automation_v1_device_tasks_list_tasks |
| high_risk | POST | /automation/v1/device_tasks | eset_automation_v1_device_tasks_create_task |
| restricted_read | GET | /automation/v1/device_tasks/{taskUuid} | eset_automation_v1_device_tasks_get_task |
| high_risk | DELETE | /automation/v1/device_tasks/{taskUuid} | eset_automation_v1_device_tasks_delete_task |
| restricted_read | GET | /automation/v1/device_tasks/{taskUuid}/runs | eset_automation_v1_device_tasks_list_task_runs |
| high_risk | POST | /automation/v1/device_tasks/{taskUuid}:updateTaskTargets | eset_automation_v1_device_tasks_update_task_targets |
| high_risk | POST | /automation/v1/device_tasks/{taskUuid}:updateTaskTriggers | eset_automation_v1_device_tasks_update_task_triggers |
| read | GET | /device-management/v1/device_groups | eset_device_management_v1_device_groups_list_groups |
| read | GET | /device-management/v1/device_groups/{groupUuid}/devices | eset_device_management_v1_device_groups_list_member_devices |
| restricted_read | GET | /device-management/v1/devices | eset_device_management_v1_devices_list_devices |
| restricted_read | GET | /device-management/v1/devices/{deviceUuid} | eset_device_management_v1_devices_get_device |
| read | GET | /device-management/v1/devices/{deviceUuid}/applications | eset_device_management_v1_devices_list_installed_applications |
| write | POST | /device-management/v1/devices/{deviceUuid}:move | eset_device_management_v1_devices_move_device |
| write | POST | /device-management/v1/devices/{deviceUuid}:rename | eset_device_management_v1_devices_rename_device |
| write | POST | /device-management/v1/devices/{deviceUuid}:setMasterDevice | eset_device_management_v1_devices_set_master_device |
| write | POST | /device-management/v1/devices/{deviceUuid}:unsetMasterDevice | eset_device_management_v1_devices_unset_master_device |
| write | POST | /device-management/v1/devices/{deviceUuid}:updateDescription | eset_device_management_v1_devices_update_device_description |
| restricted_read | GET | /device-management/v1/devices:batchGet | eset_device_management_v1_devices_batch_get_devices |
| high_risk | POST | /device-management/v1/devices:batchImport | eset_device_management_v1_devices_import_device_batch |
| restricted_read | GET | /iam/v2/permissions | eset_iam_v2_permissions_list_permissions |
| restricted_read | GET | /iam/v2/role-assignments | eset_iam_v2_identity_provider_list_roles |
| high_risk | POST | /iam/v2/role-assignments:assignRole | eset_iam_v2_identity_provider_assign_role |
| high_risk | POST | /iam/v2/role-assignments:revokeRole | eset_iam_v2_identity_provider_revoke_role |
| read | GET | /iam/v2/roles | eset_iam_v2_roles_list_role_definitions |
| high_risk | POST | /iam/v2/roles | eset_iam_v2_roles_create_role |
| read | GET | /iam/v2/roles/{roleName} | eset_iam_v2_roles_get_role |
| high_risk | DELETE | /iam/v2/roles/{roleName} | eset_iam_v2_roles_delete_role |
| restricted_read | GET | /iam/v2/user-accounts | eset_iam_v2_user_accounts_list_user_accounts |
| restricted_read | GET | /iam/v2/user-accounts/{userAccountUuid} | eset_iam_v2_user_accounts_get_user_account |
| read | GET | /incident-management/v1/detections | eset_incident_management_v1_detections_list_detections |
| read | GET | /incident-management/v1/detections/{detectionUuid} | eset_incident_management_v1_detections_get_detection |
| read | GET | /incident-management/v2/detection-groups | eset_incident_management_v2_detection_groups_list_detect_65e02d |
| read | GET | /incident-management/v2/detection-groups/{detectionGroupUuid} | eset_incident_management_v2_detection_groups_get_detection_group |
| write | POST | /incident-management/v2/detection-groups/{detectionGroupUuid}:resolve | eset_incident_management_v2_detection_groups_resolve_det_707936 |
| read | POST | /incident-management/v2/detection-groups:search | eset_incident_management_v2_detection_groups_search_dete_345a2f |
| read | GET | /incident-management/v2/detections | eset_incident_management_v2_detections_list_detections |
| read | GET | /incident-management/v2/detections/{detectionUuid} | eset_incident_management_v2_detections_get_detection |
| write | POST | /incident-management/v2/detections/{detectionUuid}:resolve | eset_incident_management_v2_detections_resolve_detection |
| read | POST | /incident-management/v2/detections:batchGet | eset_incident_management_v2_detections_batch_get_detections |
| read | GET | /incident-management/v2/edr-rule-exclusions | eset_incident_management_v2_edr_rule_exclusions_list_edr_c11733 |
| high_risk | POST | /incident-management/v2/edr-rule-exclusions | eset_incident_management_v2_edr_rule_exclusions_create_e_443c18 |
| read | GET | /incident-management/v2/edr-rule-exclusions/{exclusionUuid} | eset_incident_management_v2_edr_rule_exclusions_get_edr__52abe0 |
| high_risk | DELETE | /incident-management/v2/edr-rule-exclusions/{exclusionUuid} | eset_incident_management_v2_edr_rule_exclusions_delete_e_950429 |
| high_risk | POST | /incident-management/v2/edr-rule-exclusions/{exclusionUuid}:updateDefinition | eset_incident_management_v2_edr_rule_exclusions_update_e_28414b |
| read | GET | /incident-management/v2/edr-rules | eset_incident_management_v2_edr_rules_list_edr_rules |
| high_risk | POST | /incident-management/v2/edr-rules | eset_incident_management_v2_edr_rules_create_edr_rule |
| read | GET | /incident-management/v2/edr-rules/{ruleUuid} | eset_incident_management_v2_edr_rules_get_edr_rule |
| high_risk | DELETE | /incident-management/v2/edr-rules/{ruleUuid} | eset_incident_management_v2_edr_rules_delete_edr_rule |
| high_risk | POST | /incident-management/v2/edr-rules/{ruleUuid}:disable | eset_incident_management_v2_edr_rules_disable_edr_rule |
| write | POST | /incident-management/v2/edr-rules/{ruleUuid}:enable | eset_incident_management_v2_edr_rules_enable_edr_rule |
| high_risk | POST | /incident-management/v2/edr-rules/{ruleUuid}:updateDefinition | eset_incident_management_v2_edr_rules_update_edr_rule_definition |
| read | GET | /incident-management/v2/incidents | eset_incident_management_v2_incidents_list_incidents |
| read | GET | /incident-management/v2/incidents/{incidentUuid} | eset_incident_management_v2_incidents_get_incident |
| write | POST | /incident-management/v2/incidents/{incidentUuid}/basic-attributes:update | eset_incident_management_v2_incidents_update_incident_ba_db07bc |
| read | GET | /incident-management/v2/incidents/{incidentUuid}/comments | eset_incident_management_v2_incident_comments_list_incid_ca69bf |
| write | POST | /incident-management/v2/incidents/{incidentUuid}/comments | eset_incident_management_v2_incident_comments_create_inc_277ad1 |
| read | GET | /incident-management/v2/incidents/{incidentUuid}/comments/{commentUuid} | eset_incident_management_v2_incident_comments_get_incide_36d05e |
| high_risk | DELETE | /incident-management/v2/incidents/{incidentUuid}/comments/{commentUuid} | eset_incident_management_v2_incident_comments_delete_inc_8ce43a |
| write | POST | /incident-management/v2/incidents/{incidentUuid}/comments/{commentUuid}/text:update | eset_incident_management_v2_incident_comments_update_inc_59e352 |
| write | POST | /incident-management/v2/incidents/{incidentUuid}:close | eset_incident_management_v2_incidents_close_incident |
| write | POST | /incident-management/v2/incidents/{incidentUuid}:reopen | eset_incident_management_v2_incidents_reopen_incident |
| read | GET | /incident-management/v3/incidents | eset_incident_management_v3_incidents_list_incidents |
| write | PATCH | /incident-management/v3/incidents/{incident.uuid} | eset_incident_management_v3_incidents_update_incident |
| read | GET | /incident-management/v3/incidents/{incidentUuid} | eset_incident_management_v3_incidents_get_incident |
| read | GET | /incident-management/v3/incidents/{incidentUuid}/comments | eset_incident_management_v3_incident_comments_list_incid_635bfc |
| write | POST | /incident-management/v3/incidents/{incidentUuid}/comments | eset_incident_management_v3_incident_comments_create_inc_d6b917 |
| read | GET | /incident-management/v3/incidents/{incidentUuid}/comments/{commentUuid} | eset_incident_management_v3_incident_comments_get_incide_2720c2 |
| high_risk | DELETE | /incident-management/v3/incidents/{incidentUuid}/comments/{commentUuid} | eset_incident_management_v3_incident_comments_delete_inc_f177d3 |
| write | POST | /incident-management/v3/incidents/{incidentUuid}/comments/{commentUuid}:updateText | eset_incident_management_v3_incident_comments_update_inc_fdc106 |
| restricted_read | GET | /incident-management/v3/incidents/{incidentUuid}/indicators | eset_incident_management_v3_incidents_list_incident_indicators |
| restricted_read | GET | /incident-management/v3/incidents/{incidentUuid}/indicators/{indicatorUuid} | eset_incident_management_v3_incidents_get_incident_indicator |
| write | POST | /incident-management/v3/incidents/{incidentUuid}:close | eset_incident_management_v3_incidents_close_incident |
| write | POST | /incident-management/v3/incidents/{incidentUuid}:reopen | eset_incident_management_v3_incidents_reopen_incident |
| write | POST | /incident-management/v3/incidents/{incidentUuid}:startProgress | eset_incident_management_v3_incidents_start_incident_progress |
| restricted_read | GET | /incident-management/v3/indicators | eset_incident_management_v3_indicators_list_indicators |
| restricted_read | GET | /incident-management/v3/indicators/{indicatorUuid} | eset_incident_management_v3_indicators_get_indicator |
| write | POST | /installer-management/v1/gpo-sccm-files:generate | eset_installer_management_v1_installers_generate_gpo_sccm_file |
| restricted_read | GET | /installer-management/v1/installers | eset_installer_management_v1_installers_list_installers |
| high_risk | POST | /installer-management/v1/installers | eset_installer_management_v1_installers_create_installer |
| restricted_read | GET | /installer-management/v1/installers/{installerUuid} | eset_installer_management_v1_installers_get_installer |
| high_risk | DELETE | /installer-management/v1/installers/{installerUuid} | eset_installer_management_v1_installers_delete_installer |
| high_risk | POST | /mobile-device-management/v1/mobile-devices:batchActivateProduct | eset_mobile_device_management_v1_mobile_devices_batch_ac_bdd8aa |
| restricted_read | POST | /mobile-device-management/v1/mobile-devices:batchGetEnrollmentLinks | eset_mobile_device_management_v1_mobile_devices_batch_ge_3a43d6 |
| read | GET | /network-access-protection/v1/policies/{policyUuid}/ip-sets | eset_network_access_protection_v1_network_access_configu_6c3784 |
| high_risk | POST | /network-access-protection/v1/policies/{policyUuid}/ip-sets/{ipSet.uuid}:update | eset_network_access_protection_v1_network_access_configu_8715b6 |
| read | GET | /network-access-protection/v1/policies/{policyUuid}/ip-sets/{ipSetUuid} | eset_network_access_protection_v1_network_access_configu_c9dd65 |
| read | GET | /patch-management/v1/application-patching-processes/recent/details | eset_patch_management_v1_patch_management_list_recent_ap_8c5ddc |
| read | GET | /patch-management/v1/device-patches | eset_patch_management_v1_unpatched_devices_list_device_patches |
| read | GET | /patch-management/v1/patching-process-details | eset_patch_management_v1_patch_management_list_device_pa_e39c31 |
| restricted_read | GET | /policy-management/v2/policies | eset_policy_management_v2_policies_list_policies |
| high_risk | POST | /policy-management/v2/policies | eset_policy_management_v2_policies_create_policy |
| restricted_read | GET | /policy-management/v2/policies/{policyUuid} | eset_policy_management_v2_policies_get_policy |
| high_risk | DELETE | /policy-management/v2/policies/{policyUuid} | eset_policy_management_v2_policies_delete_policy |
| read | GET | /policy-management/v2/policy-assignments | eset_policy_management_v2_policy_assignments_list_policy_3737c0 |
| high_risk | POST | /policy-management/v2/policy-assignments | eset_policy_management_v2_policy_assignments_assign_policy |
| read | GET | /policy-management/v2/policy-assignments/{assignmentUuid} | eset_policy_management_v2_policy_assignments_get_policy__53201c |
| high_risk | DELETE | /policy-management/v2/policy-assignments/{assignmentUuid} | eset_policy_management_v2_policy_assignments_unassign_policy |
| high_risk | POST | /policy-management/v2/policy-assignments/{assignmentUuid}:updateRanking | eset_policy_management_v2_policy_assignments_update_poli_d0b404 |
| restricted_read | GET | /quarantine-management/v1/quarantined-objects | eset_quarantine_management_v1_quarantined_objects_list_q_3820fd |
| restricted_read | GET | /quarantine-management/v1/quarantined-objects/count | eset_quarantine_management_v1_quarantined_objects_get_qu_950b4e |
| restricted_read | GET | /quarantine-management/v1/quarantined-objects/{objectUuid} | eset_quarantine_management_v1_quarantined_objects_get_qu_6dd7c3 |
| high_risk | POST | /quarantine-management/v1/quarantined-objects:batchDelete | eset_quarantine_management_v1_quarantined_objects_batch__effb47 |
| high_risk | POST | /quarantine-management/v1/quarantined-objects:batchRestore | eset_quarantine_management_v1_quarantined_objects_batch__e12f32 |
| high_risk | POST | /quarantine-management/v1/quarantined-objects:purge | eset_quarantine_management_v1_quarantined_objects_purge__552333 |
| high_risk | POST | /quarantine-management/v1/quarantined-objects:restore | eset_quarantine_management_v1_quarantined_objects_restor_c923fe |
| restricted_read | GET | /user-management/v1/users | eset_user_management_v1_users_list_users |
| restricted_read | GET | /user-management/v1/users/{userUuid} | eset_user_management_v1_users_get_user |
| restricted_read | POST | /user-management/v1/users:batchGetUsers | eset_user_management_v1_users_batch_get_users |
| read | GET | /vulnerability-management/v1/device-os-vulnerabilities | eset_vulnerability_management_v1_vulnerable_devices_list_57fca4 |
| read | GET | /vulnerability-management/v1/device-vulnerabilities | eset_vulnerability_management_v1_vulnerable_devices_list_8388ad |
| read | GET | /vulnerability-management/v1/scans/recent | eset_vulnerability_management_v1_vulnerability_managemen_0fa5f1 |
| read | GET | /vulnerability-management/v1/vulnerable-devices | eset_vulnerability_management_v1_vulnerable_devices_list_2950d2 |
| read | GET | /web-access-protection/v2/policies/{policyUuid}/web-address-rules | eset_web_access_protection_v2_web_address_rules_configur_925e44 |
| high_risk | PUT | /web-access-protection/v2/policies/{policyUuid}/web-address-rules/{addressRuleUuid}/domains | eset_web_access_protection_v2_web_address_rules_configur_1ac272 |

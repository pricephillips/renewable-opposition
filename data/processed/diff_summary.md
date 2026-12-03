# Processed data diff

What the last build changed in `data/processed/`, compared with the previous commit. Rows are matched on `id`.

## Row counts

| Entity | Added | Removed | Modified |
|---|---|---|---|
| restrictions | 4 | 17 | 211 |
| contested_projects | 0 | 0 | 15 |
| cases | 0 | 0 | 0 |
| state_policies | 0 | 0 | 0 |

## Tracked field changes

| Entity | Row | Column | Before | After |
|---|---|---|---|---|
| contested_projects | con_b217c60cbb (Sandstone Creek Solar Project, MI) | outcome | blocked_unverified | pending |
| contested_projects | con_b217c60cbb (Sandstone Creek Solar Project, MI) | finality_evidence | outcome_label_only | resolution: https://case-law.vlex.com/vid/sandstone-creek-solar-llc-902718894 |
| contested_projects | con_b217c60cbb (Sandstone Creek Solar Project, MI) | severity_score | 4 | 3 |

## Detail

### restrictions

| @@ | id | state | jurisdiction | primary_source_verdict | primary_source_access | primary_source_url | currency | status_as_of | months_in_force | evidence_level | verification | primary_source_checked_on |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| -> | res_38e1be9a2f | AL | Fort Payne |  |  |  | in_force | 2026-09-23 | 5.3->5.6 | compiled_flagged | unverified |  |
| -> | res_683dbf36c2 | CA | Imperial |  |  |  | in_force | 2026-09-23 | 5.8->6.0 | compiled_record | unverified |  |
| -> | res_d800b671a0 | CA | Morgan Hill |  |  |  | in_force | 2026-09-23 | 3.0->3.2 | compiled_record | unverified |  |
| -> | res_773d6222c2 | CA | Morro Bay |  |  |  | in_force | 2026-09-23 | 21.9->22.2 | compiled_record | unverified |  |
| -> | res_d15e0601e4 | CA | San Juan Capistrano | confirmed | opened | https://ecode360.com/44277491 | in_force | 2026-10-08 | 20.3->20.5 | primary_source | verified | 2026-10-08 |
| -> | res_e9f1af5f5d | CO | Grand County | confirmed | archived | https://www.co.grand.co.us/AgendaCenter/ViewFile/Minutes/_06242025-2747 | in_force | 2026-10-08 | 17.1->17.3 | primary_source | verified | 2026-10-08 |
| -> | res_1ba648b44c | CO | Grand County | confirmed | archived | https://www.co.grand.co.us/AgendaCenter/ViewFile/Minutes/_06242025-2747 | in_force | 2026-10-08 | 17.1->17.3 | primary_source | verified | 2026-10-08 |
| -> | res_b0a803b9a1 | CO | Grand County | confirmed | archived | https://www.co.grand.co.us/AgendaCenter/ViewFile/Minutes/_06242025-2747 | in_force | 2026-10-08 | 17.1->17.3 | primary_source | verified | 2026-10-08 |
| -> | res_695eb1b7c2 | CT | Morris |  |  |  | in_force | 2026-05 | 6.8->7.1 | compiled_record | unverified |  |
| -> | res_5003f748a1 | IL | City of West Chicago |  |  |  | in_force | 2026-07-20 | 4.2->4.4 | compiled_record | unverified |  |
| -> | res_c0d909e774 | IL | Lee County | confirmed | opened | https://leecountyil.com/AgendaCenter/ViewFile/Minutes/_05212026-1185 | in_force | 2026-10-08 | 8.8->9.1 | primary_source | verified | 2026-10-08 |
| -> | res_c71cadf8a3 | IL | Sterling |  |  |  | in_force | 2026-09-23 | 2.6->2.8 | compiled_record | unverified |  |
| -> | res_aa0244cd30 | IL | Utica | confirmed | opened | https://utica-il.gov/wp-content/uploads/2026/01/BOARD-MEETING-11-13-25.pdf | in_force | 2026-10-08 | 7.6->7.8 | primary_source | verified | 2026-10-08 |
| -> | res_2e44b5dd8f | IL | Utica | confirmed | opened | https://utica-il.gov/wp-content/uploads/2026/01/BOARD-MEETING-11-13-25.pdf | in_force | 2026-10-08 | 7.6->7.8 | primary_source | verified | 2026-10-08 |
| -> | res_3b1b9e57c3 | IN | Dearborn County |  |  |  | in_force | 2026-04-29 | 9.1->9.3 | compiled_record | unverified |  |
| -> | res_7f59df981c | IN | Dearborn County |  |  |  | in_force | 2026-04-29 | 9.1->9.3 | compiled_record | unverified |  |
| -> | res_fb7e366860 | IN | Elkhart |  |  |  | in_force | 2026-09-23 | 3.0->3.2 | compiled_record | unverified |  |
| -> | res_474c83417c | IN | Putnam County |  |  |  | in_force | 2025-11-17 | 12.3->12.5 | compiled_record | unverified |  |
| -> | res_c1fc1fefb8 | IN | Putnam County |  |  |  | in_force | 2025-11-17 | 12.3->12.5 | compiled_record | unverified |  |
| -> | res_5ed8f61ebb | IA | Adair County |  |  |  | in_force | 2026-09-23 | 8.3->8.5 | compiled_record | unverified |  |
| -> | res_eb3be1294e | IA | Audubon County |  |  |  | in_force | 2026-09-23 | 15.5->15.7 | compiled_record | unverified |  |
| -> | res_95e862cde6 | IA | Buchanan County |  |  |  | in_force | 2026-09-23 | 10.8->11.1 | compiled_record | unverified |  |
| -> | res_04f17fbf13 | IA | Emmet County |  |  |  | in_force | 2026-09-23 | 21.9->22.2 | compiled_record | unverified |  |
| -> | res_dbb0169a99 | IA | Emmet County |  |  |  | in_force | 2026-09-23 | 21.9->22.2 | compiled_record | unverified |  |
| -> | res_8760f2ed84 | IA | Floyd County |  |  |  | in_force | 2026-09-23 | 36.8->37.1 | compiled_record | unverified |  |
| -> | res_55a77dd03c | IA | Henry County |  |  |  | in_force | 2026-09-23 | 6.4->6.6 | compiled_record | unverified |  |
| -> | res_3d9daa14e1 | IA | Jackson County |  |  |  | in_force | 2026-09-23 | 34.8->35.0 | compiled_record | unverified |  |
| -> | res_f2c9ca8cc1 | IA | Madison County |  |  |  | in_force | 2026-09-23 | 6.0->6.2 | compiled_flagged | unverified |  |
| -> | res_724be7d2ef | IA | Palo Alto County |  |  |  | in_force | 2026-09-23 | 18.4->18.7 | compiled_record | unverified |  |
| -> | res_1549faef18 | IA | Plymouth County |  |  |  | in_force | 2026-06-16 | 5.3->5.6 | compiled_record | unverified |  |
| -> | res_2e86541afe | IA | Shelby County | confirmed | archived | https://shelbycounty.iowa.gov/files/meetings/2026-03-17_minutes_2701.pdf | in_force | 2026-10-08 | 8.3->8.5 | primary_source | verified | 2026-10-08 |
| -> | res_652e45dcbf | IA | Shelby County | confirmed | archived | https://shelbycounty.iowa.gov/files/meetings/2026-03-17_minutes_2701.pdf | in_force | 2026-10-08 | 8.3->8.5 | primary_source | verified | 2026-10-08 |
| -> | res_2ba4ec788f | IA | Shelby County | confirmed | archived | https://shelbycounty.iowa.gov/files/meetings/2026-03-17_minutes_2701.pdf | in_force | 2026-10-08 | 8.3->8.5 | primary_source | verified | 2026-10-08 |
| -> | res_d81d000eb7 | IA | Sioux County |  |  |  | in_force | 2026-07-31 | 5.3->5.6 | compiled_record | unverified |  |
| -> | res_527a1dc866 | IA | Story County |  |  |  | in_force | 2026-09-23 | 17.3->17.5 | compiled_record | unverified |  |
| -> | res_da8d7392d2 | IA | Taylor County |  |  |  | in_force | 2026-09-23 | 6.6->6.9 | compiled_record | unverified |  |
| -> | res_ab4f6055cb | IA | Taylor County |  |  |  | in_force | 2026-09-23 | 6.6->6.9 | compiled_record | unverified |  |
| -> | res_af963b1c8d | KS | Brown County | confirmed | opened | https://www.brcoks.org/AgendaCenter/ViewFile/Minutes/_03022026-94 | in_force | 2026-11-22 | 8.8->9.0 | primary_source | verified | 2026-10-31 |
| -> | res_0d2122ecfe | KS | Brown County | confirmed | opened | https://www.brcoks.org/AgendaCenter/ViewFile/Minutes/_03022026-94 | in_force | 2026-11-22 | 8.8->9.0 | primary_source | verified | 2026-10-31 |
| -> | res_4386dd0d91 | KS | Dickinson County |  |  |  | in_force | 2026-09-23 | 3.9->4.1 | compiled_record | unverified |  |
| -> | res_faab116695 | KS | Dickinson County |  |  |  | in_force | 2026-09-23 | 3.9->4.1 | compiled_record | unverified |  |
| -> | res_e4af898e31 | KS | Dickinson County |  |  |  | in_force | 2026-09-23 | 3.9->4.1 | compiled_record | unverified |  |
| -> | res_2e8dc51d4b | KS | El Dorado |  |  |  | in_force->lapsed_unconfirmed | 2026-09-23 | 4.4->4.6 | compiled_record | unverified |  |
| -> | res_0110318ca3 | KS | Lyon County |  |  |  | in_force | 2026-07-31 | 4.1->4.3 | compiled_record | unverified |  |
| -> | res_ac1d7084ff | KS | Marion County |  |  |  | in_force | 2026-09-23 | 8.8->9.0 | compiled_record | unverified |  |
| -> | res_80626f807b | KS | Neosho County |  |  |  | in_force | 2026-09-23 | 6.2->6.5 | compiled_record | unverified |  |
| -> | res_5c78669185 | KS | Riley County | confirmed | opened | https://rileycoks.api.civicclerk.com/v1/Meetings/GetMeetingFileStream(fileId=6663,plainText=false) | in_force | 2026-10-08 | 6.3->6.5 | primary_source | verified | 2026-10-08 |
| -> | res_6a34b6143a | KS | Sedgwick County |  |  |  | in_force | 2026-09-23 | 8.5->8.7 | compiled_record | unverified |  |
| -> | res_8b4294e62e | KS | Sedgwick County |  |  |  | in_force | 2026-09-23 | 5.3->5.5 | compiled_record | unverified |  |
| -> | res_f9da48d14b | KS | South Hutchinson |  |  |  | in_force | 2026-09-23 | 6.0->6.2 | compiled_record | unverified |  |
| -> | res_83d055e0a7 | LA | Iberville Parish |  |  |  | in_force | 2026-09-23 | 4.4->4.6 | compiled_record | unverified |  |
| -> | res_8c04d9587b | ME | Warren |  |  |  | in_force | 2026-09-23 | 4.6->4.8 | compiled_record | unverified |  |
| -> | res_53467fb306 | MA | Gill |  |  |  | in_force | 2026-09-23 | 6.7->7.0 | compiled_record | unverified |  |
| -> | res_4a0069a5be | MI | Allendale Township |  |  |  | in_force | 2026-07-31 | 5.6->5.8 | compiled_record | unverified |  |
| -> | res_a83d69672e | MI | Allendale Township |  |  |  | in_force | 2026-07-31 | 5.6->5.8 | compiled_record | unverified |  |
| -> | res_27db754062 | MI | Allendale Township |  |  |  | in_force | 2026-07-31 | 5.6->5.8 | compiled_record | unverified |  |
| -> | res_18eeb625cc | MI | Comstock Charter Township |  |  |  | in_force | 2026-09-23 | 8.3->8.6 | compiled_record | unverified |  |
| -> | res_13b2c28c4d | MI | Comstock Charter Township |  |  |  | in_force | 2026-09-23 | 8.3->8.6 | compiled_record | unverified |  |
| -> | res_0a3624cb01 | MI | Fayette Township (Hillsdale County) | confirmed | opened | https://www.mipublicnotices.com/#/?noticeId=71ae3fb8-19cf-48c2-be53-42a21154479a | pending | 2026-10-08 | 4.8->5.1 | primary_source | verified | 2026-10-08 |
| -> | res_eabd8ef980 | MI | Fayette Township (Hillsdale County) | confirmed | opened | https://www.mipublicnotices.com/#/?noticeId=71ae3fb8-19cf-48c2-be53-42a21154479a | pending | 2026-10-08 | 4.8->5.1 | primary_source | verified | 2026-10-08 |
| -> | res_afc4608b28 | MI | Gun Plain Charter Township |  |  |  | in_force | 2026-09-23 | 3.7->3.9 | compiled_record | unverified |  |
| -> | res_c2a43ef06b | MI | Hillsdale Township (Hillsdale County) |  |  |  | in_force | 2026-09-23 | 5.6->5.8 | compiled_record | unverified |  |
| -> | res_17332b412a | MI | Hillsdale Township (Hillsdale County) |  |  |  | in_force | 2026-09-23 | 5.6->5.8 | compiled_record | unverified |  |
| -> | res_47f6518d82 | MI | Hillsdale Township (Hillsdale County) |  |  |  | in_force | 2026-09-23 | 5.6->5.8 | compiled_record | unverified |  |
| -> | res_56fcf2fc81 | MI | Huron County (solar and battery storage) |  |  |  | in_force | 2026-09-23 | 6.5->6.7 | compiled_record | unverified |  |
| -> | res_2a180b4ea5 | MI | Huron County (solar and battery storage) |  |  |  | in_force | 2026-09-23 | 6.5->6.7 | compiled_record | unverified |  |
| -> | res_daead303c0 | MI | Kalamazoo |  |  |  | in_force | 2026-09-23 | 3.3->3.5 | compiled_record | unverified |  |
| -> | res_20b5316c49 | MI | Kalamazoo Township |  |  |  | in_force | 2026-09-23 | 4.0->4.2 | compiled_record | unverified |  |
| --- | res_5006f40b4e | MI | Oshtemo Charter Township |  |  |  | lapsed_unconfirmed | 2026-09-23 | 12.0 | compiled_record | unverified |  |
| -> | res_78310c4fca | MI | Oshtemo Charter Township |  |  |  | in_force | 2026-09-23 | 3.5->3.7 | compiled_record | unverified |  |
| -> | res_bc38ac7804 | MI | Portage |  |  |  | in_force | 2026-09-23 | 9.1->9.3 | compiled_record | unverified |  |
| -> | res_7c97b89755 | MI | Webster Township |  |  |  | in_force | 2026-09-23 | 7.2->7.4 | compiled_record | unverified |  |
| -> | res_c4c80a20c4 | MI | Zeeland Charter Township |  |  |  | in_force | 2026-09-23 | 2.8->3.1 | compiled_record | unverified |  |
| -> | res_66ae09c41d | MI | Zeeland Charter Township |  |  |  | in_force | 2026-09-23 | 2.8->3.1 | compiled_record | unverified |  |
| -> | res_b32fa63fd5 | MI | Zeeland Charter Township |  |  |  | in_force | 2026-09-23 | 2.8->3.1 | compiled_record | unverified |  |
| -> | res_f5525d524f | MN | Freeborn County |  |  |  | in_force | 2026-09-23 | 15.2->15.5 | compiled_record | unverified |  |
| -> | res_937d40a25c | MO | Cedar County |  |  |  | in_force | 2026-09-23 | 2.6->2.8 | compiled_record | unverified |  |
| -> | res_a986d9d2c2 | MO | Cedar County |  |  |  | in_force | 2026-09-23 | 2.6->2.8 | compiled_record | unverified |  |
| -> | res_79b5d401a8 | MO | Cedar County |  |  |  | in_force | 2026-09-23 | 2.6->2.8 | compiled_record | unverified |  |
| -> | res_d9e7cf22f1 | MO | City of Independence |  |  |  | in_force | 2026-09-23 | 4.7->4.9 | compiled_record | unverified |  |
| -> | res_1ac7711660 | MO | Jackson County |  |  |  | in_force | 2026-06-22 | 5.1->5.4 | compiled_record | unverified |  |
| -> | res_c0e713e505 | MO | Stone County |  |  |  | in_force | 2026-09-23 | 5.7->6.0 | compiled_record | unverified |  |
| -> | res_06095f1a6a | MO | Stone County |  |  |  | in_force | 2026-09-23 | 5.7->6.0 | compiled_record | unverified |  |
| -> | res_fb095cb6d9 | MO | Stone County |  |  |  | in_force | 2026-09-23 | 5.7->6.0 | compiled_record | unverified |  |
| -> | res_1464729221 | MO | Webster County |  |  |  | in_force | 2026-06-16 | 5.3->5.6 | compiled_record | unverified |  |
| -> | res_f7ec40763c | MO | Webster County |  |  |  | in_force | 2026-06-16 | 5.3->5.6 | compiled_record | unverified |  |
| -> | res_90075f68f1 | MO | Webster County |  |  |  | in_force | 2026-06-16 | 5.3->5.6 | compiled_record | unverified |  |
| -> | res_c559f680e0 | NE | Butler County |  |  |  | in_force | 2026-09-23 | 8.3->8.6 | compiled_record | unverified |  |
| -> | res_cb62666be7 | NE | Butler County |  |  |  | in_force | 2026-09-23 | 8.3->8.6 | compiled_record | unverified |  |
| -> | res_da68be2daf | NE | Butler County |  |  |  | in_force | 2026-09-23 | 8.3->8.6 | compiled_record | unverified |  |
| -> | res_e843ecae6e | NE | Fillmore County |  |  |  | in_force | 2026-09-23 | 5.1->5.3 | compiled_record | unverified |  |
| -> | res_d6473e9e31 | NE | Furnas County | confirmed | opened | https://furnascounty.ne.gov/wp-content/uploads/sites/47/2025/08/MINUTES-8-26-25.pdf | in_force | 2026-10-08 | 15.0->15.2 | primary_source | verified | 2026-10-08 |
| -> | res_522547f218 | NE | Furnas County | confirmed | opened | https://furnascounty.ne.gov/wp-content/uploads/sites/47/2025/08/MINUTES-8-26-25.pdf | in_force | 2026-10-08 | 15.0->15.2 | primary_source | verified | 2026-10-08 |
| -> | res_d94d5862e5 | NE | McPherson County |  |  |  | in_force | 2026-09-23 | 5.5->5.8 | compiled_record | unverified |  |
| -> | res_67731ac7c4 | NE | McPherson County |  |  |  | in_force | 2026-09-23 | 5.5->5.8 | compiled_record | unverified |  |
| -> | res_844a301e31 | NE | McPherson County |  |  |  | in_force | 2026-09-23 | 5.5->5.8 | compiled_record | unverified |  |
| -> | res_fdd5a827a8 | NE | Seward County |  |  |  | in_force | 2026-09-23 | 39.8->40.1 | compiled_record | unverified |  |
| -> | res_4ede468ab4 | NE | Seward County |  |  |  | in_force | 2026-09-23 | 39.8->40.1 | compiled_record | unverified |  |
| -> | res_a1cc1c1c0d | NE | Seward County |  |  |  | in_force | 2026-09-23 | 39.8->40.1 | compiled_record | unverified |  |
| -> | res_f0138898e6 | NY | Amsterdam |  |  |  | in_force | 2026-09-23 | 11.8->12.0 | compiled_flagged | unverified |  |
| -> | res_cdad6a0cc5 | NY | Amsterdam |  |  |  | in_force | 2026-09-23 | 11.8->12.0 | compiled_flagged | unverified |  |
| -> | res_f2fbb7f97d | NY | Arietta |  |  |  | in_force | 2026-09-23 | 5.4->5.6 | compiled_record | unverified |  |
| -> | res_4f04d73fe8 | NY | Athens | confirmed | opened | https://townofathensny.gov/minutes/2026/797-08-17-2026-reg-meeting/file.html | in_force | 2026-10-08 | 8.8->9.1 | primary_source | verified | 2026-10-08 |
| -> | res_339b87c3bc | NY | Babylon |  |  |  | in_force | 2026-09-23 | 29.7->29.9 | compiled_record | unverified |  |
| -> | res_25f533c224 | NY | Bedford |  |  |  | in_force | 2026-09-23 | 27.4->27.7 | compiled_record | unverified |  |
| -> | res_ac4e90f582 | NY | Benson |  |  |  | in_force | 2026-09-23 | 6.8->7.1 | compiled_flagged | unverified |  |
| -> | res_337e1aa287 | NY | Berne |  |  |  | in_force | 2026-09-23 | 18.7->18.9 | compiled_record | unverified |  |
| -> | res_db4c9ecfa0 | NY | Berne |  |  |  | in_force | 2026-09-23 | 18.7->18.9 | compiled_record | unverified |  |
| -> | res_2c3ebcd3e6 | NY | Byron |  |  |  | in_force | 2026-09-23 | 7.6->7.8 | compiled_record | unverified |  |
| -> | res_b0e70bce37 | NY | Byron | confirmed | opened | https://townofbyronny.gov/wp-content/uploads/2026/05/Town-Board-Meeting-4-8-26.pdf | in_force | 2026-10-08 | 7.6->7.8 | primary_source | verified | 2026-10-08 |
| -> | res_4dceb69d13 | NY | Camillus |  |  |  | in_force | 2026-09-23 | 8.5->8.8 | compiled_record | unverified |  |
| -> | res_37c3bfed00 | NY | Concord | confirmed | opened | https://ecode360.com/41645757 | in_force | 2026-10-08 | 28.1->28.4 | primary_source | verified | 2026-10-08 |
| -> | res_018eb34b3d | NY | Denmark (Lewis County) |  |  |  | in_force | 2026-09-23 | 9.8->10.0 | compiled_record | unverified |  |
| -> | res_cb60d4b791 | NY | Denmark (Lewis County) |  |  |  | in_force | 2026-09-23 | 9.8->10.0 | compiled_record | unverified |  |
| -> | res_f1e86e0b1b | NY | Ellery |  |  |  | in_force | 2026-09-23 | 5.8->6.1 | compiled_flagged | unverified |  |
| -> | res_1ab1233ef7 | NY | Ellery |  |  |  | in_force | 2026-09-23 | 5.8->6.1 | compiled_flagged | unverified |  |
| -> | res_fdc0bd59fd | NY | Ellery |  |  |  | in_force | 2026-09-23 | 5.8->6.1 | compiled_flagged | unverified |  |
| -> | res_810c008942 | NY | Glen Cove |  |  |  | in_force | 2026-09-23 | 18.4->18.7 | compiled_flagged | unverified |  |
| -> | res_65076926b6 | NY | Greig (Lewis County) |  |  |  | in_force | 2026-09-23 | 10.8->11.1 | compiled_record | unverified |  |
| -> | res_a74cf4bff7 | NY | Greig (Lewis County) |  |  |  | in_force | 2026-09-23 | 10.8->11.1 | compiled_record | unverified |  |
| -> | res_250a8b4c8d | NY | Greig (Lewis County) |  |  |  | in_force | 2026-09-23 | 10.8->11.1 | compiled_record | unverified |  |
| -> | res_c44a2c3b91 | NY | Hempstead |  |  |  | in_force | 2026-09-23 | 20.8->21.1 | compiled_record | unverified |  |
| -> | res_052a61f368 | NY | Huntington |  |  |  | in_force | 2026-09-23 | 5.8->6.1 | compiled_flagged | unverified |  |
| -> | res_beaaa41e63 | NY | Hurley |  |  |  | in_force | 2026-09-23 | 13.9->14.1 | compiled_record | unverified |  |
| -> | res_89a27e52ab | NY | Islip | confirmed | opened | https://ecode360.com/7707027 | in_force | 2026-10-08 | 32.2->32.5 | primary_source | verified | 2026-10-08 |
| -> | res_d70061dcc7 | NY | Lysander (Onondaga County) | confirmed | opened | https://ecode360.com/35892349 | in_force | 2026-10-08 | 38.2->38.4 | primary_source | verified | 2026-10-08 |
| -> | res_8a9ca78001 | NY | Mentz | confirmed | opened | https://www.cayugacounty.gov/DocumentCenter/View/31233/06-30-25-Town-of-Mentz-Special-Board-Meeting-Minutes | in_force | 2026-10-08 | 17.8->18.1 | primary_source | verified | 2026-10-08 |
| -> | res_d2f7cc44db | NY | Milton (Saratoga County) | confirmed | opened | https://www.miltonny.gov/Document_center/Town%20Board/2025/Resolutions/76-2025%20-%20Local%20Law%204-2025.pdf?t=202512181055130 | in_force | 2026-10-08 | 23.8->24.1 | primary_source | verified | 2026-10-08 |
| -> | res_9ef0c42509 | NY | Milton (Saratoga County) | confirmed | opened | https://www.miltonny.gov/Document_center/Town%20Board/2025/Resolutions/76-2025%20-%20Local%20Law%204-2025.pdf?t=202512181055130 | in_force | 2026-10-08 | 23.8->24.1 | primary_source | verified | 2026-10-08 |
| -> | res_415c0abafe | NY | Mina |  |  |  | in_force | 2026-09-23 | 18.8->19.0 | compiled_record | unverified |  |
| -> | res_739028e13e | NY | Norfolk | confirmed | opened | https://norfolkny.com/wp-content/uploads/2025/09/Town-Board-June-12-2025.pdf | in_force | 2026-10-08 | 17.8->18.1 | primary_source | verified | 2026-10-08 |
| -> | res_ec8c140b2a | NY | Oswego City | confirmed | opened | https://oswegony.api.civicclerk.com/v1/Meetings/GetMeetingFileStream(fileId=1952,plainText=false) | in_force | 2026-10-08 | 15.5->15.7 | primary_source | verified | 2026-10-08 |
| -> | res_c7a491e45b | NY | Oswego City | confirmed | opened | https://oswegony.api.civicclerk.com/v1/Meetings/GetMeetingFileStream(fileId=1952,plainText=false) | in_force | 2026-10-08 | 15.5->15.7 | primary_source | verified | 2026-10-08 |
| -> | res_2048a509c2 | NY | Oswego City | confirmed | opened | https://oswegony.api.civicclerk.com/v1/Meetings/GetMeetingFileStream(fileId=1952,plainText=false) | in_force | 2026-10-08 | 15.5->15.7 | primary_source | verified | 2026-10-08 |
| -> | res_8d6bce7db5 | NY | Oyster Bay |  |  |  | in_force | 2026-09-23 | 31.8->32.1 | compiled_record | unverified |  |
| -> | res_6d03ba619a | NY | Salem |  |  |  | in_force | 2025-10-08 | 13.6->13.8 | compiled_record | unverified |  |
| -> | res_3592f44a5f | NY | Schroeppel | confirmed | opened | https://www.schroeppelny.gov/tfiles/folder3450/2026-02-10%20Town%20Board%20Meeting.pdf | in_force | 2026-10-08 | 9.5->9.8 | primary_source | verified | 2026-10-08 |
| -> | res_7c75cd47b3 | NY | Southold |  |  |  | in_force | 2026-09-23 | 45.8->46.1 | compiled_record | unverified |  |
| -> | res_df5a8f6e89 | NY | Spafford |  |  |  | in_force | 2026-09-23 | 6.4->6.6 | compiled_record | unverified |  |
| -> | res_827ab8c445 | NY | Stanford | confirmed | opened | https://stanfordny.gov/wp-content/uploads/2024/11/Resolution-of-Adoption-for-LL-2-of-2024-Moratorium.pdf | in_force | 2026-10-08 | 24.4->24.6 | primary_source | verified | 2026-10-08 |
| -> | res_301b6660ab | NY | Stanford | confirmed | opened | https://stanfordny.gov/wp-content/uploads/2024/11/Resolution-of-Adoption-for-LL-2-of-2024-Moratorium.pdf | in_force | 2026-10-08 | 24.4->24.6 | primary_source | verified | 2026-10-08 |
| -> | res_688f0e010e | NY | Stockport |  |  |  | in_force | 2026-09-23 | 5.8->6.1 | compiled_flagged | unverified |  |
| -> | res_32ee6ac456 | NY | Syracuse |  |  |  | in_force | 2026-02 | 9.8->10.1 | compiled_flagged | unverified |  |
| -> | res_7a7feac939 | NY | Ticonderoga |  |  |  | in_force->lapsed_unconfirmed | 2026-09-23 | 6.8->7.0 | compiled_record | unverified |  |
| -> | res_53ad076814 | NY | Town of Dunkirk (Chautauqua County) |  |  |  | in_force | 2026-09-23 | 14.8->15.1 | compiled_record | unverified |  |
| -> | res_af396eff30 | NY | Town of Lewis (Lewis County) |  |  |  | in_force | 2026-09-23 | 8.3->8.6 | compiled_record | unverified |  |
| -> | res_1a18216e69 | NY | Town of Lewis (Lewis County) |  |  |  | in_force | 2026-09-23 | 8.3->8.6 | compiled_record | unverified |  |
| -> | res_9f3308cab1 | NY | Town of Lewis (Lewis County) |  |  |  | in_force | 2026-09-23 | 8.3->8.6 | compiled_record | unverified |  |
| -> | res_253610cf32 | NY | Town of Marcellus | confirmed | opened | https://townofmarcellusny.gov/wp-content/uploads/2026-5-6-.pdf | in_force | 2026-10-08 | 6.7->6.9 | primary_source | verified | 2026-10-08 |
| -> | res_35efeb1fb2 | NY | Town of Northampton |  |  |  | in_force | 2026-09-23 | 8.8->9.1 | compiled_record | unverified |  |
| -> | res_98610a30d4 | NY | Town of Orangetown |  |  |  | in_force | 2026-09-23 | 3.0->3.3 | compiled_record | unverified |  |
| -> | res_13585c4d9b | NY | Town of Sherburne |  |  |  | in_force | 2026-01-14 | 10.4->10.6 | compiled_record | unverified |  |
| -> | res_72227f0bb2 | NY | Victory |  |  |  | in_force | 2024-10-14 | 25.4->25.6 | compiled_record | unverified |  |
| -> | res_215875f89d | NY | Village of Mayville |  |  |  | in_force | 2026-09-23 | 17.8->18.1 | compiled_record | unverified |  |
| -> | res_430b703492 | NY | Wilton | confirmed | opened | https://townofwilton.ny.gov/government/meeting-minutes/town-board-minutes-06-04-26/ | in_force | 2026-10-08 | 5.8->6.1 | primary_source | verified | 2026-10-08 |
| -> | res_75251bd006 | NC | City of Wilson |  |  |  | in_force | 2026-09-23 | 6.2->6.4 | compiled_flagged | unverified |  |
| -> | res_121f280a3c | NC | Pasquotank County (solar) |  |  |  | in_force | 2026-09-23 | 4.2->4.4 | compiled_record | unverified |  |
| -> | res_a75112e36b | ND | Dunn County |  |  |  | in_force | 2026-03-18 | 8.3->8.5 | compiled_record | unverified |  |
| -> | res_f75f6d74fe | ND | Dunn County |  |  |  | in_force | 2026-03-18 | 8.3->8.5 | compiled_record | unverified |  |
| -> | res_a7fa2b30f4 | OH | Shawnee Township |  |  |  | in_force | 2026-04-13 | 7.4->7.7 | compiled_record | unverified |  |
| -> | res_a4760c6fff | OH | Shawnee Township |  |  |  | in_force | 2026-04-13 | 7.4->7.7 | compiled_record | unverified |  |
| -> | res_f56ae22ddd | OH | Village of Lordstown |  |  |  | in_force | 2026-09-23 | 4.7->4.9 | compiled_record | unverified |  |
| -> | res_cf0a4c6640 | OR | City of Hillsboro | ->confirmed | ->opened | ->https://hillsboro-oregon.civicweb.net/document/262111/City%20Council%20Special%20Meeting%20-%2027%20Jul%202026.pdf?handle=24C9E75157324A69B363BB7B1252D317 | lapsed_unconfirmed | 2026-07-27->2026-11-26 | 3.9 | compiled_record->primary_source | unverified->verified | ->2026-11-26 |
| -> | res_243cf763f3 | PA | Bensalem Township |  |  |  | in_force | 2026-07-31 | 5.6->5.8 | compiled_record | unverified |  |
| -> | res_91dd06320d | PA | Bensalem Township |  |  |  | in_force | 2026-07-31 | 5.6->5.8 | compiled_record | unverified |  |
| -> | res_dfb0e7fab7 | PA | West Mahanoy Township |  |  |  | in_force | 2026-09-23 | 2.4->2.6 | compiled_record | unverified |  |
| -> | res_5e4ee7185f | SC | Clarendon County |  |  |  | in_force | 2026-09-23 | 2.4->2.6 | compiled_record | unverified |  |
| -> | res_efd77e0084 | SC | Sumter County |  |  |  | in_force | 2026-09-23 | 3.5->3.7 | compiled_record | unverified |  |
| -> | res_a433db3007 | SC | Sumter County |  |  |  | in_force | 2026-09-23 | 3.5->3.7 | compiled_record | unverified |  |
| -> | res_feb8d9a2ca | SD | Turner County |  |  |  | in_force | 2026-09-23 | 15.0->15.2 | compiled_record | unverified |  |
| -> | res_c54aa497ff | SD | Turner County |  |  |  | in_force | 2026-09-23 | 15.0->15.2 | compiled_record | unverified |  |
| -> | res_ffe719f142 | TN | Anderson County |  |  |  | in_force | 2026-09-23 | 5.4->5.6 | compiled_flagged | unverified |  |
| -> | res_fbd8b99662 | TN | Cocke County |  |  |  | in_force | 2026-09-23 | 5.4->5.6 | compiled_record | unverified |  |
| -> | res_feaccae59d | UT | Iron County |  |  |  | in_force | 2026-07-31 | 6.0->6.2 | compiled_record | unverified |  |
| -> | res_02f577b0a1 | UT | Milford |  |  |  | in_force | 2026-09-23 | 5.3->5.6 | compiled_record | unverified |  |
| -> | res_238bbaf8f5 | WA | Black Diamond |  |  |  | in_force | 2026-09-23 | 8.8->9.0 | compiled_record | unverified |  |
| -> | res_31ac77819c | WA | Duvall |  |  |  | in_force | 2026-09-23 | 5.8->6.0 | compiled_record | unverified |  |
| -> | res_2b9a846f42 | WA | Enumclaw |  |  |  | in_force | 2026-09-23 | 21.1->21.3 | compiled_record | unverified |  |
| -> | res_faf4dafac9 | WA | Kitsap County |  |  |  | in_force | 2026-09-23 | 17.5->17.7 | compiled_record | unverified |  |
| -> | res_93ca4a5f53 | WA | Lincoln County |  |  |  | in_force | 2026-09-23 | 2.8->3.1 | compiled_record | unverified |  |
| -> | res_16e52010b0 | WA | Mount Vernon |  |  |  | in_force->lapsed_unconfirmed | 2026-09-23 | 17.9->18.0 | compiled_record | unverified |  |
| -> | res_8a23ab8b48 | WA | North Bend |  |  |  | in_force | 2026-09-23 | 6.2->6.5 | compiled_record | unverified |  |
| -> | res_5c7bab9e31 | WA | Puyallup |  |  |  | in_force | 2026-09-23 | 5.8->6.1 | compiled_record | unverified |  |
| -> | res_ea436715ca | WA | Snoqualmie |  |  |  | in_force | 2026-09-23 | 6.0->6.2 | compiled_record | unverified |  |
| -> | res_fbc32b9a1a | WI | Door County |  |  |  | in_force | 2026-09-23 | 6.0->6.2 | compiled_record | unverified |  |
| -> | res_14d759540f | WI | Monroe County |  |  |  | in_force | 2026-07-31 | 4.2->4.4 | compiled_record | unverified |  |
| -> | res_b87383a66e | KS | Cherokee County | confirmed | opened | https://www.cherokeecountyks.gov/main/component/easyfolderlistingpro/?view=download&format=raw&data=eNpFUE1PwzAM_SvId7Rmmwq4R8QRCe08KcpatwvKRxVcJ2wI8d9Jmlac7Pfs9_RshULgD2OLMHozUICO8SAQtFUT8XnwfbLkXCKfX721mll7R4EfylpWQmIKVcgLhdBsoykRx3_TXCcEKReuoOcqdcpSgQ1CKW1l9VwwncamigKZWcXr4prh7kTsTYo5B-_2zb5d3UZtaHM75j0hHstUvvugog86WemdPJGjm7oYkm_5jOlbfgT_SX1cXMIfEOge124exjU13WcdiLdIXCJnVTGq_lr-At0FRWZfslwi0JemW732iODyp6D7_QMb4HMY | in_force | 2026-11-20 | 11.1->11.4 | primary_source | verified |  |
| -> | res_87d3ae709d | KS | Cherokee County | confirmed | opened | https://www.cherokeecountyks.gov/main/component/easyfolderlistingpro/?view=download&format=raw&data=eNpFUE1PwzAM_SvId7Rmmwq4R8QRCe08KcpatwvKRxVcJ2wI8d9Jmlac7Pfs9_RshULgD2OLMHozUICO8SAQtFUT8XnwfbLkXCKfX721mll7R4EfylpWQmIKVcgLhdBsoykRx3_TXCcEKReuoOcqdcpSgQ1CKW1l9VwwncamigKZWcXr4prh7kTsTYo5B-_2zb5d3UZtaHM75j0hHstUvvugog86WemdPJGjm7oYkm_5jOlbfgT_SX1cXMIfEOge124exjU13WcdiLdIXCJnVTGq_lr-At0FRWZfslwi0JemW732iODyp6D7_QMb4HMY | in_force | 2026-11-20 | 11.1->11.4 | primary_source | verified |  |
| -> | res_ef13884340 | KS | Cherokee County | confirmed | opened | https://www.cherokeecountyks.gov/main/component/easyfolderlistingpro/?view=download&format=raw&data=eNpFUE1PwzAM_SvId7Rmmwq4R8QRCe08KcpatwvKRxVcJ2wI8d9Jmlac7Pfs9_RshULgD2OLMHozUICO8SAQtFUT8XnwfbLkXCKfX721mll7R4EfylpWQmIKVcgLhdBsoykRx3_TXCcEKReuoOcqdcpSgQ1CKW1l9VwwncamigKZWcXr4prh7kTsTYo5B-_2zb5d3UZtaHM75j0hHstUvvugog86WemdPJGjm7oYkm_5jOlbfgT_SX1cXMIfEOge124exjU13WcdiLdIXCJnVTGq_lr-At0FRWZfslwi0JemW732iODyp6D7_QMb4HMY | in_force | 2026-11-20 | 11.1->11.4 | primary_source | verified |  |
| -> | res_06983fc527 | IA | Clarke County | confirmed | opened | https://clarkecounty.iowa.gov/wp-content/uploads/2025/01/12-16-2024.pdf | in_force | 2024-12-16 | 23.3->23.6 | primary_source | verified |  |
| -> | res_bdff8bd6ce | AR | Carroll County |  |  |  | in_force |  | 18.8->19.1 | report_citation | unverified |  |
| -> | res_83371d0298 | AR | Carroll County |  |  |  | in_force |  | 18.8->19.1 | report_citation | unverified |  |
| -> | res_fef7abd18a | KS | Wabaunsee County |  |  |  | in_force |  | 42.8->43.1 | report_citation | unverified |  |
| --- | res_634e7b90cf | NC | Herndon |  |  |  | in_force |  |  | report_citation | unverified |  |
| --- | res_b74210fb25 | NE | Gage County |  |  |  | lapsed_unconfirmed |  | 4.0 | report_citation | unverified |  |
| --- | res_805639de1b | NE | Gage County |  |  |  | lapsed_unconfirmed |  | 4.0 | report_citation | unverified |  |
| -> | res_978e990261 | NE | Greeley County |  |  |  | in_force |  | 31.8->32.1 | report_citation | unverified |  |
| -> | res_21b64ad370 | NE | Greeley County |  |  |  | in_force |  | 31.8->32.1 | report_citation | unverified |  |
| --- | res_ca209e6ab9 | NE | Knox County |  |  |  | in_force |  |  | report_citation | unverified |  |
| --- | res_42d328ae4a | NE | Knox County |  |  |  | in_force |  |  | report_citation | unverified |  |

32 further rows not shown.

### contested_projects

| @@ | id | state | project_name | severity_score | outcome | finality_evidence | verification | county_severe_restriction_ids | resolution_url | resolution_access | resolution_date |
|---|---|---|---|---|---|---|---|---|---|---|---|

15 further rows not shown.

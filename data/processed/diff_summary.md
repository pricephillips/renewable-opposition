# Processed data diff

What the last build changed in `data/processed/`, compared with the previous commit. Rows are matched on `id`.

## Row counts

| Entity | Added | Removed | Modified |
|---|---|---|---|
| restrictions | 0 | 0 | 60 |
| contested_projects | 0 | 0 | 0 |
| cases | 0 | 0 | 0 |
| state_policies | 0 | 0 | 0 |

## Column changes

- contested_projects: added `developer`, `developer_sources`

## Tracked field changes

No changes to outcome, status, case_status, finality_evidence, severity_score.

## Detail

### restrictions

| @@ | id | state | jurisdiction | currency | months_in_force |
|---|---|---|---|---|---|
| -> | res_683dbf36c2 | CA | Imperial | in_force | 6.1->6.2 |
| -> | res_d15e0601e4 | CA | San Juan Capistrano | in_force | 20.6->20.7 |
| -> | res_e9f1af5f5d | CO | Grand County | in_force | 17.4->17.5 |
| -> | res_1ba648b44c | CO | Grand County | in_force | 17.4->17.5 |
| -> | res_b0a803b9a1 | CO | Grand County | in_force | 17.4->17.5 |
| -> | res_aa0244cd30 | IL | Utica | in_force | 7.9->8.0 |
| -> | res_2e44b5dd8f | IL | Utica | in_force | 7.9->8.0 |
| -> | res_3b1b9e57c3 | IN | Dearborn County | in_force | 9.4->9.5 |
| -> | res_7f59df981c | IN | Dearborn County | in_force | 9.4->9.5 |
| -> | res_fb7e366860 | IN | Elkhart | in_force | 3.3->3.4 |
| -> | res_5ed8f61ebb | IA | Adair County | in_force | 8.6->8.7 |
| -> | res_eb3be1294e | IA | Audubon County | in_force | 15.8->15.9 |
| -> | res_4386dd0d91 | KS | Dickinson County | in_force | 4.2->4.3 |
| -> | res_faab116695 | KS | Dickinson County | in_force | 4.2->4.3 |
| -> | res_e4af898e31 | KS | Dickinson County | in_force | 4.2->4.3 |
| -> | res_5c78669185 | KS | Riley County | in_force | 6.6->6.7 |
| -> | res_83d055e0a7 | LA | Iberville Parish | in_force | 4.7->4.8 |
| -> | res_afc4608b28 | MI | Gun Plain Charter Township | in_force | 4.0->4.1 |
| -> | res_c2a43ef06b | MI | Hillsdale Township (Hillsdale County) | in_force | 5.9->6.0 |
| -> | res_17332b412a | MI | Hillsdale Township (Hillsdale County) | in_force | 5.9->6.0 |
| -> | res_47f6518d82 | MI | Hillsdale Township (Hillsdale County) | in_force | 5.9->6.0 |
| -> | res_56fcf2fc81 | MI | Huron County (solar and battery storage) | in_force | 6.8->6.9 |
| -> | res_2a180b4ea5 | MI | Huron County (solar and battery storage) | in_force | 6.8->6.9 |
| -> | res_20b5316c49 | MI | Kalamazoo Township | in_force | 4.3->4.4 |
| -> | res_bc38ac7804 | MI | Portage | in_force | 9.4->9.5 |
| -> | res_7c97b89755 | MI | Webster Township | in_force | 7.5->7.6 |
| -> | res_d9e7cf22f1 | MO | City of Independence | in_force | 5.0->5.1 |
| -> | res_f2fbb7f97d | NY | Arietta | in_force | 5.7->5.8 |
| -> | res_337e1aa287 | NY | Berne | in_force | 19.0->19.1 |
| -> | res_db4c9ecfa0 | NY | Berne | in_force | 19.0->19.1 |
| -> | res_2c3ebcd3e6 | NY | Byron | in_force | 7.9->8.0 |
| -> | res_b0e70bce37 | NY | Byron | in_force | 7.9->8.0 |
| -> | res_018eb34b3d | NY | Denmark (Lewis County) | in_force | 10.1->10.2 |
| -> | res_cb60d4b791 | NY | Denmark (Lewis County) | in_force | 10.1->10.2 |
| -> | res_beaaa41e63 | NY | Hurley | in_force | 14.2->14.3 |
| -> | res_d70061dcc7 | NY | Lysander (Onondaga County) | in_force | 38.5->38.6 |
| -> | res_253610cf32 | NY | Town of Marcellus | in_force | 7.0->7.1 |
| -> | res_75251bd006 | NC | City of Wilson | in_force | 6.5->6.6 |
| -> | res_a75112e36b | ND | Dunn County | in_force | 8.6->8.7 |
| -> | res_f75f6d74fe | ND | Dunn County | in_force | 8.6->8.7 |
| -> | res_f56ae22ddd | OH | Village of Lordstown | in_force | 5.0->5.1 |
| -> | res_dfb0e7fab7 | PA | West Mahanoy Township | in_force | 2.7->2.8 |
| -> | res_ffe719f142 | TN | Anderson County | in_force | 5.7->5.8 |
| -> | res_fbd8b99662 | TN | Cocke County | in_force | 5.7->5.8 |
| -> | res_238bbaf8f5 | WA | Black Diamond | in_force | 9.1->9.2 |
| -> | res_2b9a846f42 | WA | Enumclaw | in_force | 21.4->21.5 |
| -> | res_faf4dafac9 | WA | Kitsap County | in_force->lapsed_unconfirmed | 17.9 |
| -> | res_14d759540f | WI | Monroe County | in_force | 4.5->4.6 |
| -> | res_96ea8a1174 | KY | Nicholas County | in_force | 2.6->2.7 |
| -> | res_41dacebc09 | KS | Bourbon County | in_force | 5.7->5.8 |
| -> | res_fdbf3b9e3d | KS | Bourbon County | in_force | 5.7->5.8 |
| -> | res_ea5a10d01b | KS | Crawford County | in_force | 11.8->11.9 |
| -> | res_bcee17309a | KS | Crawford County | in_force | 11.8->11.9 |
| -> | res_6cf52bebf8 | NY | Elba | in_force | 4.9->5.0 |
| -> | res_533ec0969c | NY | Elba | in_force | 4.9->5.0 |
| -> | res_b4bc4c55f3 | NY | Elba | in_force | 4.9->5.0 |
| -> | res_5b852970a2 | NY | Huntington | in_force | 5.9->6.0 |
| -> | res_e446c988bc | NY | Ellery | in_force | 5.9->6.0 |
| -> | res_3db785b1d0 | NY | Ellery | in_force | 5.9->6.0 |
| -> | res_4a2e6800bd | NY | Ellery | in_force | 5.9->6.0 |

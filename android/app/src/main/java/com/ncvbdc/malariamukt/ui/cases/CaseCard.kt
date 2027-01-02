package com.ncvbdc.malariamukt.ui.cases

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.LocationOn
import androidx.compose.material.icons.filled.ReportProblem
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import com.ncvbdc.malariamukt.data.MalariaCase
import com.ncvbdc.malariamukt.ui.components.AppCard
import com.ncvbdc.malariamukt.ui.components.Avatar
import com.ncvbdc.malariamukt.ui.components.Pill
import com.ncvbdc.malariamukt.ui.components.ProgressBar
import com.ncvbdc.malariamukt.ui.components.clean
import com.ncvbdc.malariamukt.ui.components.clinicalStateColor
import com.ncvbdc.malariamukt.ui.components.speciesColor
import com.ncvbdc.malariamukt.ui.components.speciesShort
import com.ncvbdc.malariamukt.ui.theme.Brand

@OptIn(ExperimentalLayoutApi::class)
@Composable
fun CaseCard(c: MalariaCase, modifier: Modifier = Modifier, onClick: () -> Unit) {
    val sColor = speciesColor(c.species)
    AppCard(modifier.fillMaxWidth(), onClick = onClick) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            Avatar(c.patientName, sColor, 48, label = speciesShort(c.species))
            Spacer(Modifier.width(12.dp))
            Column(Modifier.weight(1f)) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Text(c.patientName, style = MaterialTheme.typography.titleMedium, maxLines = 1, overflow = TextOverflow.Ellipsis, modifier = Modifier.weight(1f, fill = false))
                    if (c.severeDangerSigns) {
                        Spacer(Modifier.width(6.dp))
                        Icon(Icons.Filled.ReportProblem, "Severe", tint = Brand.Danger, modifier = Modifier.size(18.dp))
                    }
                }
                Text(
                    "${c.caseUid} · ${c.ageYears.clean()}y ${c.sex.take(1)}",
                    style = MaterialTheme.typography.bodySmall,
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                )
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Icon(Icons.Filled.LocationOn, null, Modifier.size(14.dp), tint = MaterialTheme.colorScheme.onSurfaceVariant)
                    Text(
                        "${c.village}, ${c.block}",
                        style = MaterialTheme.typography.bodySmall,
                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                        maxLines = 1, overflow = TextOverflow.Ellipsis,
                    )
                }
            }
        }
        Spacer(Modifier.height(12.dp))
        FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
            val dis = c.diseaseType.ifBlank { "Malaria" }
            Pill(dis, if (dis == "Malaria") Brand.Navy else Brand.Teal, filled = dis != "Malaria")
            Pill(c.clinicalState.ifBlank { "Under Treatment" }, clinicalStateColor(c.clinicalState))
            Pill(c.testType, MaterialTheme.colorScheme.primary)
            Pill(c.caseClassification, MaterialTheme.colorScheme.secondary)
        }
        if (c.pqTotalDays > 0) {
            Spacer(Modifier.height(12.dp))
            Row(verticalAlignment = Alignment.CenterVertically) {
                Text("Primaquine", style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                Spacer(Modifier.weight(1f))
                Text("${c.pqDaysCompleted}/${c.pqTotalDays} days", style = MaterialTheme.typography.labelSmall, color = sColor)
            }
            Spacer(Modifier.height(4.dp))
            ProgressBar(c.pqDaysCompleted.toFloat() / c.pqTotalDays, sColor)
        }
    }
}

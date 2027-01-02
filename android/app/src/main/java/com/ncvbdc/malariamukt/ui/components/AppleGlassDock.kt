package com.ncvbdc.malariamukt.ui.components

import androidx.compose.animation.core.Spring
import androidx.compose.animation.core.animateDpAsState
import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.spring
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.offset
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.alpha
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.scale
import androidx.compose.ui.draw.shadow
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.luminance
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.ncvbdc.malariamukt.ui.theme.Brand

data class DockTab(
    val route: String,
    val label: String,
    val icon: ImageVector,
    val selectedIcon: ImageVector,
    val gradientStart: Color,
    val gradientEnd: Color,
)

@Composable
fun AppleGlassDock(
    tabs: List<DockTab>,
    currentRoute: String?,
    onSelect: (DockTab) -> Unit,
    modifier: Modifier = Modifier,
) {
    val isDark = MaterialTheme.colorScheme.background.luminance() < 0.5f
    val dockShape = RoundedCornerShape(30.dp)

    val glassFill = if (isDark) {
        Brush.verticalGradient(
            listOf(
                Color(0xEB222C3E),
                Color(0xE0161D2A),
                Color(0xF0101621),
            )
        )
    } else {
        Brush.verticalGradient(
            listOf(
                Color(0xF5FFFFFF),
                Color(0xE8F1F6FE),
                Color(0xF0E6EEFA),
            )
        )
    }

    val rimBrush = if (isDark) {
        Brush.verticalGradient(
            listOf(
                Color.White.copy(alpha = 0.30f),
                Color.White.copy(alpha = 0.08f),
            )
        )
    } else {
        Brush.verticalGradient(
            listOf(
                Color.White.copy(alpha = 0.95f),
                Brand.Royal.copy(alpha = 0.16f),
                Color(0xFF94A3B8).copy(alpha = 0.28f),
            )
        )
    }

    Box(
        modifier = modifier
            .fillMaxWidth()
            .navigationBarsPadding()
            .padding(horizontal = 14.dp, vertical = 8.dp),
        contentAlignment = Alignment.Center,
    ) {
        Box(
            modifier = Modifier
                .fillMaxWidth()
                .shadow(
                    elevation = if (isDark) 20.dp else 14.dp,
                    shape = dockShape,
                    ambientColor = if (isDark) Color.Black.copy(alpha = 0.55f) else Brand.Navy.copy(alpha = 0.18f),
                    spotColor = if (isDark) Color.Black.copy(alpha = 0.55f) else Brand.Navy.copy(alpha = 0.22f),
                )
                .clip(dockShape)
                .background(glassFill)
                .border(1.25.dp, rimBrush, dockShape),
        ) {
            // Subtle top inner specular highlight sheen
            Box(
                modifier = Modifier
                    .fillMaxWidth()
                    .height(1.dp)
                    .align(Alignment.TopCenter)
                    .background(
                        Brush.horizontalGradient(
                            listOf(
                                Color.Transparent,
                                Color.White.copy(alpha = if (isDark) 0.22f else 0.90f),
                                Color.Transparent,
                            )
                        )
                    ),
            )

            Row(
                modifier = Modifier
                    .fillMaxWidth()
                    .padding(horizontal = 8.dp, vertical = 7.dp),
                horizontalArrangement = Arrangement.SpaceEvenly,
                verticalAlignment = Alignment.Bottom,
            ) {
                tabs.forEach { tab ->
                    val selected = currentRoute == tab.route
                    AppleDockItem(
                        tab = tab,
                        selected = selected,
                        isDark = isDark,
                        onClick = { onSelect(tab) },
                        modifier = Modifier.weight(1f),
                    )
                }
            }
        }
    }
}

@Composable
private fun AppleDockItem(
    tab: DockTab,
    selected: Boolean,
    isDark: Boolean,
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
) {
    val scale by animateFloatAsState(
        targetValue = if (selected) 1.10f else 1.0f,
        animationSpec = spring(
            dampingRatio = Spring.DampingRatioMediumBouncy,
            stiffness = Spring.StiffnessMediumLow,
        ),
        label = "dockScale",
    )
    val liftY by animateDpAsState(
        targetValue = if (selected) (-3).dp else 0.dp,
        animationSpec = spring(
            dampingRatio = Spring.DampingRatioMediumBouncy,
            stiffness = Spring.StiffnessMediumLow,
        ),
        label = "dockLift",
    )
    val tileSize by animateDpAsState(
        targetValue = if (selected) 42.dp else 37.dp,
        animationSpec = spring(stiffness = Spring.StiffnessMediumLow),
        label = "dockTile",
    )
    val dotAlpha by animateFloatAsState(
        targetValue = if (selected) 1f else 0f,
        label = "dockDot",
    )
    val squircleShape = RoundedCornerShape(13.dp)
    val interactionSource = remember { MutableInteractionSource() }

    Column(
        modifier = modifier
            .offset(y = liftY)
            .scale(scale)
            .clickable(
                interactionSource = interactionSource,
                indication = null,
                onClick = onClick,
            )
            .padding(horizontal = 2.dp, vertical = 1.dp),
        horizontalAlignment = Alignment.CenterHorizontally,
        verticalArrangement = Arrangement.Center,
    ) {
        // Apple Squircle App-Logo Tile
        Box(
            modifier = Modifier
                .size(tileSize)
                .clip(squircleShape)
                .then(
                    if (selected) {
                        Modifier
                            .background(Brush.linearGradient(listOf(tab.gradientStart, tab.gradientEnd)))
                            .border(1.dp, Color.White.copy(alpha = 0.55f), squircleShape)
                    } else {
                        Modifier
                            .background(
                                Brush.linearGradient(
                                    listOf(
                                        tab.gradientStart.copy(alpha = if (isDark) 0.20f else 0.12f),
                                        tab.gradientEnd.copy(alpha = if (isDark) 0.14f else 0.07f),
                                    )
                                )
                            )
                            .border(
                                0.8.dp,
                                tab.gradientStart.copy(alpha = if (isDark) 0.32f else 0.22f),
                                squircleShape,
                            )
                    }
                ),
            contentAlignment = Alignment.Center,
        ) {
            if (selected) {
                // Glossy top specular sheen on the active Apple squircle
                Box(
                    modifier = Modifier
                        .matchParentSize()
                        .background(
                            Brush.verticalGradient(
                                listOf(
                                    Color.White.copy(alpha = 0.36f),
                                    Color.Transparent,
                                )
                            )
                        ),
                )
            }
            Icon(
                imageVector = if (selected) tab.selectedIcon else tab.icon,
                contentDescription = tab.label,
                tint = when {
                    selected -> Color.White
                    isDark -> tab.gradientStart.copy(alpha = 0.95f)
                    else -> tab.gradientEnd
                },
                modifier = Modifier.size(if (selected) 22.dp else 20.dp),
            )
        }

        Spacer(Modifier.height(3.dp))

        Text(
            text = tab.label,
            fontSize = 10.sp,
            lineHeight = 12.sp,
            fontWeight = if (selected) FontWeight.Bold else FontWeight.Medium,
            color = when {
                selected && isDark -> Color.White
                selected -> tab.gradientEnd
                else -> MaterialTheme.colorScheme.onSurfaceVariant.copy(alpha = 0.85f)
            },
            maxLines = 1,
            overflow = TextOverflow.Ellipsis,
        )

        Spacer(Modifier.height(2.dp))

        // Apple Dock active indicator pill dot
        Box(
            modifier = Modifier
                .alpha(dotAlpha)
                .width(14.dp)
                .height(3.dp)
                .clip(CircleShape)
                .background(Brush.horizontalGradient(listOf(tab.gradientStart, tab.gradientEnd))),
        )
    }
}

#ifndef NRIO_BLOCKSDS_CARD_COMPAT_H
#define NRIO_BLOCKSDS_CARD_COMPAT_H

/* BlocksDS names for the same volatile Slot-1 registers used by r20. */
#define CARD_CR1H    REG_AUXSPICNTH
#define CARD_CR2     REG_ROMCTRL
#define CARD_COMMAND REG_CARD_COMMAND
#define CARD_DATA_RD REG_CARD_DATA_RD

#endif
